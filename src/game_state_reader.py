from __future__ import annotations

import ctypes
import json
import os
import re
import struct
import sys
import time
from ctypes import wintypes
from pathlib import Path


PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
MEM_COMMIT = 0x1000
PAGE_NOACCESS = 0x01
PAGE_GUARD = 0x100

# Fingerprint and offsets recovered from the trainer's version check and
# wanted-component lookup. The live reads below target the game's main image.
GAME_PE_TIMESTAMP = 0x6AF783D4
PLAYER_POINTER_RVA = 0xAB56E38
PLAYER_COMPONENT_TYPE = 3
WANTED_COMPONENT_ID = 0x4A
PLAYER_COMPONENTS_COUNT_RVA = 0xABBEECC
PLAYER_COMPONENT_INDEX_BASE_RVA = 0xABBEED8
PLAYER_COMPONENT_INFO_BASE_RVA = 0xABBEEE8
WANTED_LEVEL_OFFSET = 0x5F2C
WANTED_POINTS_OFFSET = 0x5F28
PAUSE_STATE_RVA = 0x74F7468
PAUSED_STATE_VALUE = 2
PLAYER_CHARACTER_COMPONENT_ID = 7
# Component 7, field 0x33C, identifies the controlled protagonist in the live
# Game Master session (Lucía=0, Jason=1). The old 0x318 field can disagree when
# Lucía is active, so do not use it to identify the player.
PLAYER_CHARACTER_VALUE_OFFSET = 0x33C
CHARACTER_BY_PLAYER_FIELD_VALUE = {0x1: "Jason", 0x0: "Lucía"}
# In the current Game Master layout, the bank value is in component 26,
# field 0x8B4. Resolve the component pool index from the active entity each read.
BANK_COMPONENT_ID = 26
BANK_BALANCE_OFFSET = 0x8B4
BANK_VERIFIED_COMPONENT_INDEX = 15808
BANK_FALLBACK_COMPONENT_INDICES = (BANK_VERIFIED_COMPONENT_INDEX,)
BANK_BALANCE_TOLERANCE = 100_000
BANK_CALIBRATION_TOLERANCE = 1_000
BANK_STABLE_READS = 2
BANK_MAX_STABLE_JUMP = 5_000_000
BANK_CACHE_VERSION = 4
DIRECT_BANK_POINTER_ID = -1
MAX_BANK_CALIBRATION_SCAN_BYTES = 8 * 1024 * 1024 * 1024
BANK_SCAN_CHUNK_SIZE = 1024 * 1024
PAGE_READWRITE = 0x04
PAGE_WRITECOPY = 0x08
PAGE_EXECUTE_READWRITE = 0x40
PAGE_EXECUTE_WRITECOPY = 0x80
ENTITY_LIMIT = 0x20000
MAX_BANK_BALANCE = 0x7FFFFFFF
MAX_USER_ADDRESS = 0x7FFFFFFF0000


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wintypes.DWORD),
        ("PartitionId", wintypes.WORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wintypes.DWORD),
        ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
    ]


class GameStateReader:
    """Reads wanted level and pause state from the active game process."""

    def __init__(self) -> None:
        self._image_cache: dict[int, tuple[int, int]] = {}
        self._last_scan_at: dict[int, float] = {}
        self._last_bank_balance: dict[int, int] = {}
        self._bank_candidate_state: dict[int, dict[tuple[int, int, int], tuple[int, int]]] = {}
        self._bank_warnings: dict[int, tuple[int, int]] = {}
        self._last_image_scan_detail = ""
        self._last_image_module_paths: dict[int, str] = {}
        local_appdata = Path(
            os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
        )
        self._bank_cache_path = (
            local_appdata
            / "Scripts.d1m0nr"
            / "GTA-VI-Rich-Presence"
            / "bank_balance_cache.json"
        )
        (
            self._persisted_bank_balance,
            self._persisted_bank_pointer,
        ) = self._load_persisted_bank_balance()
        self._calibrated_bank_pointer = self._persisted_bank_pointer
        self._bank_direct_pointer_pid: int | None = None
        self._kernel32 = None
        if sys.platform == "win32":
            self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            self._configure_api()

    def _configure_api(self) -> None:
        assert self._kernel32 is not None
        self._kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self._kernel32.OpenProcess.restype = wintypes.HANDLE
        self._kernel32.ReadProcessMemory.argtypes = [
            wintypes.HANDLE,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        self._kernel32.ReadProcessMemory.restype = wintypes.BOOL
        self._kernel32.VirtualQueryEx.argtypes = [
            wintypes.HANDLE,
            ctypes.c_void_p,
            ctypes.POINTER(MEMORY_BASIC_INFORMATION),
            ctypes.c_size_t,
        ]
        self._kernel32.VirtualQueryEx.restype = ctypes.c_size_t
        self._kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        self._kernel32.CloseHandle.restype = wintypes.BOOL

    def clear_cache(self, pid: int | None = None) -> None:
        if pid is None:
            self._image_cache.clear()
            self._last_scan_at.clear()
            self._last_bank_balance.clear()
            self._bank_candidate_state.clear()
            self._bank_warnings.clear()
        else:
            self._image_cache.pop(pid, None)
            self._last_scan_at.pop(pid, None)
            self._last_bank_balance.pop(pid, None)
            self._bank_candidate_state.pop(pid, None)
            self._bank_warnings.pop(pid, None)

    def read_game_state(self, pid: int) -> tuple[int, int, bool, int | None, str | None] | None:
        if self._kernel32 is None or ctypes.sizeof(ctypes.c_void_p) != 8:
            raise RuntimeError("La lectura del estado del juego necesita Windows de 64 bits.")

        process = self._kernel32.OpenProcess(
            PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, int(pid)
        )
        if not process:
            raise self._win_error(f"OpenProcess(PID {pid}, solo lectura)")

        try:
            image = self._image_cache.get(int(pid))
            if image is None:
                now = time.monotonic()
                if now - self._last_scan_at.get(int(pid), 0.0) < 10.0:
                    return None
                self._last_scan_at[int(pid)] = now
                candidates = self._find_game_image(process)
                image = self._resolve_game_image(process, int(pid), candidates)
                self._image_cache[int(pid)] = image

            image_base, image_size = image
            try:
                level, points, character_name, bank_component_index = self._read_player_wanted(
                    process, image_base, image_size, int(pid)
                )
                if PAUSE_STATE_RVA + 4 > image_size:
                    raise RuntimeError("El RVA del estado de pausa está fuera de Game Master.")
                pause_state = self._read_u32(process, image_base + PAUSE_STATE_RVA)
                bank_balance = self._read_bank_balance(
                    process, image_base, int(pid), bank_component_index
                )
                return level, points, pause_state == PAUSED_STATE_VALUE, bank_balance, character_name
            except OSError:
                self.clear_cache(int(pid))
                raise
        finally:
            self._kernel32.CloseHandle(process)

    def _read_bank_balance(
        self, process, image_base: int, pid: int, component_index: int | None
    ) -> int | None:
        candidates = list(dict.fromkeys(
            ([self._calibrated_bank_pointer]
             if self._calibrated_bank_pointer is not None else [])
            + [(BANK_COMPONENT_ID, index, BANK_BALANCE_OFFSET)
               for index in BANK_FALLBACK_COMPONENT_INDICES]
            + ([(BANK_COMPONENT_ID, component_index, BANK_BALANCE_OFFSET)]
               if component_index is not None else [])
        ))
        if not candidates:
            return self._last_bank_balance.get(pid, self._persisted_bank_balance)

        values: dict[tuple[int, int, int], int] = {}
        for component_id, candidate_index, field_offset in candidates:
            try:
                if component_id == DIRECT_BANK_POINTER_ID:
                    if self._bank_direct_pointer_pid != pid:
                        continue
                    address = candidate_index + field_offset
                    if not 0x10000 <= address < MAX_USER_ADDRESS:
                        continue
                else:
                    if not (0 <= component_id <= 0x100 and 0 <= candidate_index < ENTITY_LIMIT):
                        continue
                    component_info_base = self._read_u64(
                        process, image_base + PLAYER_COMPONENT_INFO_BASE_RVA
                    )
                    component_array, component_stride = struct.unpack(
                        "<QQ", self._read_exact(
                            process, component_info_base + component_id * 0x10, 0x10
                        )
                    )
                    if component_array < 0x10000 or field_offset + 4 > component_stride:
                        continue
                    address = component_array + candidate_index * component_stride + field_offset
                balance = self._read_u32(
                    process, address,
                )
            except OSError:
                continue
            if 0 < balance <= MAX_BANK_BALANCE:
                values[(component_id, candidate_index, field_offset)] = balance

        if not values:
            # Zero/unreadable candidates are not treated as the bank balance.
            return self._last_bank_balance.get(pid, self._persisted_bank_balance)

        previous_candidates = self._bank_candidate_state.setdefault(pid, {})
        next_candidates: dict[tuple[int, int, int], tuple[int, int]] = {}
        for pointer, value in values.items():
            old_value, old_count = previous_candidates.get(pointer, (None, 0))
            next_candidates[pointer] = (
                value,
                old_count + 1 if old_value == value else 1,
            )
        self._bank_candidate_state[pid] = next_candidates

        last_balance = self._last_bank_balance.get(pid, self._persisted_bank_balance)
        verified_pointer = (
            self._calibrated_bank_pointer
            if self._calibrated_bank_pointer is not None
            else (BANK_COMPONENT_ID, BANK_VERIFIED_COMPONENT_INDEX, BANK_BALANCE_OFFSET)
        )
        verified_value = values.get(verified_pointer)
        verified_streak = next_candidates.get(verified_pointer, (0, 0))[1]
        selected: int | None = None
        if verified_value is not None:
            if last_balance is None:
                if verified_streak >= BANK_STABLE_READS:
                    selected = verified_value
            elif abs(verified_value - last_balance) <= BANK_BALANCE_TOLERANCE:
                selected = verified_value
            elif (
                verified_streak >= BANK_STABLE_READS
                and abs(verified_value - last_balance)
                <= max(BANK_MAX_STABLE_JUMP, last_balance * 10)
            ):
                # Stable bank rewards can exceed the normal tolerance, but a
                # pointer suddenly reading a distant unrelated value must not
                # replace the last verified balance.
                selected = verified_value
            elif verified_streak >= BANK_STABLE_READS:
                self._bank_warnings[pid] = (verified_value, last_balance)

        dynamic_pointer = (
            (BANK_COMPONENT_ID, component_index, BANK_BALANCE_OFFSET)
            if component_index is not None else None
        )
        dynamic_value = values.get(dynamic_pointer) if dynamic_pointer is not None else None
        if (
            selected is None
            and last_balance is not None
            and dynamic_value is not None
            and abs(dynamic_value - last_balance) <= BANK_BALANCE_TOLERANCE
        ):
            # The active entity's component is a secondary candidate only
            # when it agrees with the last verified bank amount.
            selected = dynamic_value

        if selected is None:
            return last_balance

        self._last_bank_balance[pid] = selected
        if selected != self._persisted_bank_balance:
            if verified_value == selected:
                selected_pointer = verified_pointer
            elif dynamic_pointer is not None and dynamic_value == selected:
                selected_pointer = dynamic_pointer
            else:
                selected_pointer = verified_pointer
            self._persist_bank_balance(selected, selected_pointer)
        return selected

    def pop_bank_warning(self, pid: int) -> tuple[int, int] | None:
        return self._bank_warnings.pop(int(pid), None)

    def calibrate_bank_balance(
        self, pid: int, expected_balance: int, preview_only: bool = False
    ) -> list[tuple[int, int, int, int, int]] | tuple[int, int, int, int, int] | None:
        if not 0 < expected_balance <= MAX_BANK_BALANCE:
            raise ValueError("El saldo debe ser un entero positivo dentro del rango válido.")
        if self._kernel32 is None:
            raise RuntimeError("La calibración del saldo necesita Windows de 64 bits.")

        process = self._kernel32.OpenProcess(
            PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, int(pid)
        )
        if not process:
            raise self._win_error(f"OpenProcess(PID {pid}, solo lectura)")

        try:
            image = self._image_cache.get(int(pid))
            if image is None:
                images = self._find_game_image(process)
                image = self._resolve_game_image(process, int(pid), images)
                self._image_cache[int(pid)] = image
            image_base, image_size = image

            required_end = max(
                PLAYER_COMPONENTS_COUNT_RVA + 4,
                PLAYER_COMPONENT_INDEX_BASE_RVA + 8,
                PLAYER_COMPONENT_INFO_BASE_RVA + 8,
            )
            if required_end >= image_size:
                raise RuntimeError("Las tablas ECS están fuera de la imagen del juego.")

            component_count = self._read_u32(
                process, image_base + PLAYER_COMPONENTS_COUNT_RVA
            )
            component_index_base = self._read_u64(
                process, image_base + PLAYER_COMPONENT_INDEX_BASE_RVA
            )
            component_info_base = self._read_u64(
                process, image_base + PLAYER_COMPONENT_INFO_BASE_RVA
            )
            if (
                not max(BANK_COMPONENT_ID, WANTED_COMPONENT_ID) < component_count <= 0x100
                or min(component_index_base, component_info_base) < 0x10000
            ):
                raise RuntimeError("Las tablas de componentes todavía no están listas.")

            table_size = component_count * ENTITY_LIMIT * 2
            table = self._read_exact(process, component_index_base, table_size)
            active_indices: set[int] = set()
            for entity_index in range(ENTITY_LIMIT):
                slot = component_count * entity_index + BANK_COMPONENT_ID
                pool_index = struct.unpack_from("<H", table, slot * 2)[0]
                if pool_index != 0xFFFF:
                    active_indices.add(pool_index)
            active_indices.update(BANK_FALLBACK_COMPONENT_INDICES)
            if self._calibrated_bank_pointer is not None:
                old_component_id, old_index, _ = self._calibrated_bank_pointer
                if old_component_id == BANK_COMPONENT_ID:
                    active_indices.add(old_index)

            player = self._read_u64(process, image_base + PLAYER_POINTER_RVA)
            packed_entity_id = self._read_u32(process, player + 0x9C)
            active_entity_index = packed_entity_id & 0x1FFFF
            if active_entity_index >= ENTITY_LIMIT:
                raise RuntimeError("No se pudo resolver la entidad del personaje activo.")

            # Search the active protagonist's actual component instances at every
            # aligned 32-bit field, then check the known bank field across the
            # component-26 pool. This covers layouts where the bank moved to a
            # different component while keeping the scan bounded and read-only.
            active_component_indices: list[tuple[int, int]] = []
            row_start = component_count * active_entity_index
            for component_id in range(component_count):
                pool_index = struct.unpack_from("<H", table, (row_start + component_id) * 2)[0]
                if pool_index != 0xFFFF:
                    active_component_indices.append((component_id, pool_index))

            matches: list[tuple[int, int, int, int, int, int]] = []
            for component_id, pool_index in active_component_indices:
                try:
                    component_array, component_stride = struct.unpack(
                        "<QQ", self._read_exact(
                            process, component_info_base + component_id * 0x10, 0x10
                        )
                    )
                    if component_array < 0x10000 or not 4 <= component_stride <= 0x40000:
                        continue
                    component_data = self._read_exact(
                        process, component_array + pool_index * component_stride,
                        component_stride,
                    )
                except (OSError, struct.error):
                    continue
                for field_offset in range(0, component_stride - 3, 4):
                    balance = struct.unpack_from("<I", component_data, field_offset)[0]
                    if 0 < balance <= MAX_BANK_BALANCE:
                        difference = abs(balance - expected_balance)
                        if difference <= BANK_CALIBRATION_TOLERANCE:
                            matches.append((difference, 0, component_id, pool_index, field_offset, balance))

            try:
                bank_array, bank_stride = struct.unpack(
                    "<QQ", self._read_exact(
                        process, component_info_base + BANK_COMPONENT_ID * 0x10, 0x10
                    )
                )
            except (OSError, struct.error):
                bank_array, bank_stride = 0, 0
            if bank_array >= 0x10000 and BANK_BALANCE_OFFSET + 4 <= bank_stride:
                for pool_index in active_indices:
                    try:
                        balance = self._read_u32(
                            process, bank_array + pool_index * bank_stride + BANK_BALANCE_OFFSET
                        )
                    except OSError:
                        continue
                    if 0 < balance <= MAX_BANK_BALANCE:
                        difference = abs(balance - expected_balance)
                        if difference <= BANK_CALIBRATION_TOLERANCE:
                            matches.append((difference, 1, BANK_COMPONENT_ID, pool_index, BANK_BALANCE_OFFSET, balance))

            if not matches or preview_only:
                # The bank may live outside the active entity's ECS components.
                # As a last read-only fallback, search writable committed memory
                # for the manually entered value (or a value within the same
                # strict tolerance). The resulting address is session-scoped.
                memory_matches = self._scan_writable_memory_for_balance(
                    process, expected_balance
                )
                for difference, address, balance in memory_matches:
                    matches.append(
                        (difference, 2, DIRECT_BANK_POINTER_ID, address, 0, balance)
                    )
                if not matches:
                    return None

            matches.sort(key=lambda match: (match[0], match[1], match[2], match[3], match[4]))
            # A pointer can be found both through the active entity table and
            # the known bank pool. Keep one row per actual address.
            unique_matches: dict[tuple[int, int, int], tuple[int, int, int, int, int, int]] = {}
            for match in matches:
                pointer = (match[2], match[3], match[4])
                unique_matches.setdefault(pointer, match)
            matches = list(unique_matches.values())
            matches.sort(key=lambda match: (match[0], match[1], match[2], match[3], match[4]))
            if preview_only:
                return [
                    (component_id, index, offset, balance, difference)
                    for difference, _rank, component_id, index, offset, balance in matches
                ]

            _, _, selected_component, selected_index, selected_offset, selected_balance = matches[0]
            selected_pointer = (selected_component, selected_index, selected_offset)
            self._calibrated_bank_pointer = selected_pointer
            self._bank_direct_pointer_pid = (
                int(pid) if selected_component == DIRECT_BANK_POINTER_ID else None
            )
            self._last_bank_balance[int(pid)] = selected_balance
            self._bank_candidate_state[int(pid)] = {
                selected_pointer: (selected_balance, BANK_STABLE_READS)
            }
            self._bank_warnings.pop(int(pid), None)
            self._persist_bank_balance(selected_balance, selected_pointer)
            return selected_component, selected_index, selected_offset, selected_balance, len(matches)
        finally:
            self._kernel32.CloseHandle(process)

    def apply_bank_balance_candidate(
        self,
        pid: int,
        expected_balance: int,
        candidate: tuple[int, int, int, int, int],
        candidate_count: int,
    ) -> tuple[int, int, int, int, int]:
        component_id, component_index, field_offset, _scanned_value, _difference = candidate
        if self._kernel32 is None:
            raise RuntimeError("La calibración del saldo necesita Windows de 64 bits.")
        process = self._kernel32.OpenProcess(
            PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, int(pid)
        )
        if not process:
            raise self._win_error(f"OpenProcess(PID {pid}, solo lectura)")
        try:
            if component_id == DIRECT_BANK_POINTER_ID:
                address = component_index + field_offset
            else:
                image = self._image_cache.get(int(pid))
                if image is None:
                    images = self._find_game_image(process)
                    image = self._resolve_game_image(process, int(pid), images)
                    self._image_cache[int(pid)] = image
                image_base, _image_size = image
                component_info_base = self._read_u64(
                    process, image_base + PLAYER_COMPONENT_INFO_BASE_RVA
                )
                component_array, component_stride = struct.unpack(
                    "<QQ", self._read_exact(
                        process, component_info_base + component_id * 0x10, 0x10
                    )
                )
                if (
                    component_array < 0x10000
                    or component_index >= ENTITY_LIMIT
                    or field_offset + 4 > component_stride
                ):
                    raise RuntimeError("El puntero seleccionado ya no es válido.")
                address = component_array + component_index * component_stride + field_offset
            balance = self._read_u32(process, address)
            difference = abs(balance - expected_balance)
            if not 0 < balance <= MAX_BANK_BALANCE or difference > BANK_CALIBRATION_TOLERANCE:
                raise RuntimeError("El valor del puntero cambió; vuelve a calibrar el saldo.")

            selected_pointer = (component_id, component_index, field_offset)
            self._calibrated_bank_pointer = selected_pointer
            self._bank_direct_pointer_pid = (
                int(pid) if component_id == DIRECT_BANK_POINTER_ID else None
            )
            self._last_bank_balance[int(pid)] = balance
            self._bank_candidate_state[int(pid)] = {
                selected_pointer: (balance, BANK_STABLE_READS)
            }
            self._bank_warnings.pop(int(pid), None)
            self._persist_bank_balance(balance, selected_pointer)
            return component_id, component_index, field_offset, balance, candidate_count
        finally:
            self._kernel32.CloseHandle(process)

    def _scan_writable_memory_for_balance(
        self, process, expected_balance: int
    ) -> list[tuple[int, int, int]]:
        """Find aligned 32-bit values near the HUD amount in writable memory."""
        assert self._kernel32 is not None
        lower = max(1, expected_balance - BANK_CALIBRATION_TOLERANCE)
        upper = min(MAX_BANK_BALANCE, expected_balance + BANK_CALIBRATION_TOLERANCE)
        writable_protections = {
            PAGE_READWRITE,
            PAGE_WRITECOPY,
            PAGE_EXECUTE_READWRITE,
            PAGE_EXECUTE_WRITECOPY,
        }

        def readable_chunks():
            scanned = 0
            cursor = 0x10000
            info = MEMORY_BASIC_INFORMATION()
            while cursor < MAX_USER_ADDRESS and scanned < MAX_BANK_CALIBRATION_SCAN_BYTES:
                result = self._kernel32.VirtualQueryEx(
                    process,
                    ctypes.c_void_p(cursor),
                    ctypes.byref(info),
                    ctypes.sizeof(info),
                )
                if not result:
                    break
                base = info.BaseAddress or cursor
                region_size = info.RegionSize
                if not region_size:
                    break
                protect = info.Protect & 0xFF
                readable_writable = (
                    info.State == MEM_COMMIT
                    and protect in writable_protections
                    and not (info.Protect & (PAGE_NOACCESS | PAGE_GUARD))
                )
                if readable_writable:
                    region_end = base + region_size
                    address = (base + 3) & ~3
                    while address < region_end and scanned < MAX_BANK_CALIBRATION_SCAN_BYTES:
                        remaining = min(
                            BANK_SCAN_CHUNK_SIZE,
                            region_end - address,
                            MAX_BANK_CALIBRATION_SCAN_BYTES - scanned,
                        )
                        size = remaining & ~3
                        if size < 4:
                            break
                        try:
                            data = self._read_exact(process, address, size)
                        except OSError:
                            # A page may change protection while the scan is running.
                            address += size
                            scanned += size
                            continue
                        yield address, data
                        scanned += size
                        address += size
                next_cursor = base + region_size
                if next_cursor <= cursor:
                    break
                cursor = next_cursor

        exact_bytes = struct.pack("<I", expected_balance)
        exact_matches: list[tuple[int, int, int]] = []
        for address, data in readable_chunks():
            offset = data.find(exact_bytes)
            while offset >= 0:
                candidate_address = address + offset
                if candidate_address & 3 == 0:
                    exact_matches.append((0, candidate_address, expected_balance))
                if len(exact_matches) >= 4096:
                    break
                offset = data.find(exact_bytes, offset + 1)
            if len(exact_matches) >= 4096:
                break
        if exact_matches:
            return exact_matches

        # Near matches are a slower fallback, used only when no exact dword was
        # found in writable memory.
        alternatives = b"|".join(
            re.escape(struct.pack("<I", value))
            for value in range(lower, upper + 1)
        )
        value_pattern = re.compile(b"(?=(" + alternatives + b"))")
        near_matches: list[tuple[int, int, int]] = []
        for address, data in readable_chunks():
            for match in value_pattern.finditer(data):
                offset = match.start()
                candidate_address = address + offset
                if candidate_address & 3:
                    continue
                value = struct.unpack_from("<I", data, offset)[0]
                near_matches.append((abs(value - expected_balance), candidate_address, value))
                if len(near_matches) >= 4096:
                    break
            if len(near_matches) >= 4096:
                break
        near_matches.sort(key=lambda candidate: (candidate[0], candidate[1]))
        return near_matches

    def _load_persisted_bank_balance(self) -> tuple[int | None, tuple[int, int, int] | None]:
        try:
            payload = json.loads(self._bank_cache_path.read_text(encoding="utf-8"))
            balance = payload.get("balance") if isinstance(payload, dict) else None
            component_id = payload.get("component_id") if isinstance(payload, dict) else None
            component_index = payload.get("component_index") if isinstance(payload, dict) else None
            field_offset = payload.get("field_offset") if isinstance(payload, dict) else None
            if (
                isinstance(balance, int)
                and 0 < balance <= MAX_BANK_BALANCE
                and payload.get("verified") is True
                and payload.get("version") == BANK_CACHE_VERSION
                and isinstance(component_id, int)
                and isinstance(component_index, int)
                and isinstance(field_offset, int)
                and (
                    (
                        component_id == DIRECT_BANK_POINTER_ID
                        and 0x10000 <= component_index < MAX_USER_ADDRESS
                        and field_offset == 0
                    )
                    or (
                        0 <= component_id <= 0x100
                        and 0 <= component_index < ENTITY_LIMIT
                        and 0 <= field_offset <= 0x40000 - 4
                    )
                )
            ):
                return balance, (component_id, component_index, field_offset)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            pass
        return None, None

    def _persist_bank_balance(self, balance: int, pointer: tuple[int, int, int]) -> None:
        temporary_path = self._bank_cache_path.with_suffix(".json.tmp")
        try:
            self._bank_cache_path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path.write_text(
                json.dumps(
                    {
                        "balance": balance,
                        "component_id": pointer[0],
                        "component_index": pointer[1],
                        "field_offset": pointer[2],
                        "verified": True,
                        "version": BANK_CACHE_VERSION,
                    },
                    separators=(",", ":"),
                )
                + "\n",
                encoding="utf-8",
            )
            os.replace(temporary_path, self._bank_cache_path)
            self._persisted_bank_balance = balance
            self._persisted_bank_pointer = pointer
        except OSError:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass

    def _find_game_image(self, process) -> list[tuple[int, int]]:
        assert self._kernel32 is not None
        candidates: list[tuple[int, int]] = []
        module_rows = self._loaded_module_rows(process)
        self._last_image_module_paths = {base: path for base, _size, _stamp, path in module_rows}
        for base, image_size, timestamp, _path in module_rows:
            if timestamp == GAME_PE_TIMESTAMP:
                candidates.append((base, image_size))
        visited: set[int] = set()
        pe_headers: list[tuple[int, int, int]] = []
        info = MEMORY_BASIC_INFORMATION()
        cursor = 0x10000

        while cursor < MAX_USER_ADDRESS:
            result = self._kernel32.VirtualQueryEx(
                process,
                ctypes.c_void_p(cursor),
                ctypes.byref(info),
                ctypes.sizeof(info),
            )
            if not result:
                break

            base = info.BaseAddress or cursor
            allocation_base = info.AllocationBase or base
            region_size = info.RegionSize
            if not region_size:
                break

            readable = (
                info.State == MEM_COMMIT
                and info.Protect != 0
                and not (info.Protect & (PAGE_NOACCESS | PAGE_GUARD))
            )
            if readable and allocation_base not in visited:
                visited.add(allocation_base)
                pe_info = self._pe_image_info(process, allocation_base)
                if pe_info is not None:
                    timestamp, image_size = pe_info
                    if len(pe_headers) < 12:
                        pe_headers.append((allocation_base, timestamp, image_size))
                    if timestamp == GAME_PE_TIMESTAMP and (allocation_base, image_size) not in candidates:
                        candidates.append((allocation_base, image_size))

            next_cursor = base + region_size
            if next_cursor <= cursor:
                break
            cursor = next_cursor

        module_details = [
            f"{Path(path).name}@0x{base:X}[PE=0x{timestamp:08X},size=0x{size:X}]"
            for base, size, timestamp, path in module_rows
        ]
        module_details.sort(
            key=lambda item: 0 if re.search(r"larp|game|master|image", item, re.IGNORECASE) else 1
        )
        scan_details = [
            f"0x{base:X}[PE=0x{timestamp:08X},size=0x{size:X}]"
            for base, timestamp, size in pe_headers
        ]
        self._last_image_scan_detail = "; ".join((module_details or scan_details)[:18]) or "no PE headers found"
        return list(dict.fromkeys(candidates))

    def _resolve_game_image(
        self, process, pid: int, candidates: list[tuple[int, int]]
    ) -> tuple[int, int]:
        if not candidates:
            raise RuntimeError(self._game_image_error(0))
        if len(candidates) == 1:
            return candidates[0]

        valid: list[tuple[int, int]] = []
        failures: list[str] = []
        for base, image_size in candidates:
            try:
                self._read_player_wanted(process, base, image_size, pid)
                valid.append((base, image_size))
            except (OSError, RuntimeError, ValueError, struct.error, ctypes.ArgumentError) as exc:
                failures.append(f"0x{base:X}: {exc}")

        if len(valid) == 1:
            return valid[0]

        larp_valid = [
            image for image in valid
            if "larp-image" in self._last_image_module_paths.get(image[0], "").casefold()
        ]
        if len(larp_valid) == 1:
            return larp_valid[0]

        if valid:
            detail = ", ".join(f"0x{base:X}/0x{size:X}" for base, size in valid)
            raise RuntimeError(
                f"Varios módulos PE pasan la validación del jugador ({detail}); "
                "no se eligió uno automáticamente."
            )

        failure_text = "; ".join(failures[:3]) or "sin detalle"
        raise RuntimeError(
            f"Ninguna de las {len(candidates)} imágenes PE contiene estructuras válidas "
            f"del jugador: {failure_text}"
        )

    def _loaded_module_rows(self, process) -> list[tuple[int, int, int, str]]:
        """List loaded modules so a loader with unusual allocation regions can be resolved."""
        if not hasattr(ctypes, "WinDLL"):
            return []
        try:
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            enum_modules = psapi.EnumProcessModulesEx
            enum_modules.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(wintypes.HMODULE),
                wintypes.DWORD,
                ctypes.POINTER(wintypes.DWORD),
                wintypes.DWORD,
            ]
            enum_modules.restype = wintypes.BOOL
            get_module_name = psapi.GetModuleFileNameExW
            get_module_name.argtypes = [
                wintypes.HANDLE,
                wintypes.HMODULE,
                wintypes.LPWSTR,
                wintypes.DWORD,
            ]
            get_module_name.restype = wintypes.DWORD

            modules = (wintypes.HMODULE * 1024)()
            needed = wintypes.DWORD()
            if not enum_modules(process, modules, ctypes.sizeof(modules), ctypes.byref(needed), 0x03):
                return []
            count = min(int(needed.value // ctypes.sizeof(wintypes.HMODULE)), len(modules))
            rows: list[tuple[int, int, int, str]] = []
            for index in range(count):
                module = modules[index]
                base = int(module or 0)
                if base < 0x10000:
                    continue
                name_buffer = ctypes.create_unicode_buffer(32768)
                get_module_name(process, module, name_buffer, len(name_buffer))
                path = name_buffer.value
                pe_info = self._pe_image_info(process, base)
                if pe_info is not None:
                    timestamp, image_size = pe_info
                    rows.append((base, image_size, timestamp, path))
            return rows
        except (AttributeError, OSError, TypeError, ValueError):
            return []

    def _game_image_error(self, count: int) -> str:
        return (
            f"No se encontró una única imagen Game Master con PE 0x{GAME_PE_TIMESTAMP:08X} "
            f"(coincidencias: {count}). Cabeceras PE detectadas: {self._last_image_scan_detail}."
        )

    def _pe_image_info(self, process, base: int) -> tuple[int, int] | None:
        try:
            header = self._read_exact(process, base, 0x1000)
            if header[:2] != b"MZ":
                return None
            pe_offset = struct.unpack_from("<I", header, 0x3C)[0]
            if pe_offset < 0x40 or pe_offset + 0x58 > len(header):
                return None
            if header[pe_offset:pe_offset + 4] != b"PE\0\0":
                return None
            machine = struct.unpack_from("<H", header, pe_offset + 4)[0]
            timestamp = struct.unpack_from("<I", header, pe_offset + 8)[0]
            optional_magic = struct.unpack_from("<H", header, pe_offset + 24)[0]
            image_size = struct.unpack_from("<I", header, pe_offset + 80)[0]
            if machine != 0x8664 or optional_magic != 0x20B:
                return None
            if not 0x1000 < image_size < 0x40000000:
                return None
            return timestamp, image_size
        except (OSError, struct.error, ValueError):
            return None

    def _read_player_wanted(
        self, process, image_base: int, image_size: int, pid: int
    ) -> tuple[int, int, str | None, int | None]:
        required_end = max(
            PLAYER_POINTER_RVA + 8,
            PLAYER_COMPONENT_INFO_BASE_RVA + 8,
            PLAYER_COMPONENT_INDEX_BASE_RVA + 8,
            PLAYER_COMPONENTS_COUNT_RVA + 4,
        )
        if required_end >= image_size:
            raise RuntimeError("Los RVA del wanted están fuera de la imagen del juego.")

        player = self._read_u64(process, image_base + PLAYER_POINTER_RVA)
        if player < 0x10000 or (player & 3):
            raise RuntimeError("El puntero del jugador todavía no está disponible.")

        packed_entity_id = self._read_u32(process, player + 0x9C)
        entity_type = (packed_entity_id >> 17) & 0x1F
        entity_index = packed_entity_id & 0x1FFFF
        if entity_type != PLAYER_COMPONENT_TYPE or entity_index == 0x1FFFF:
            raise RuntimeError("El objeto actual no es el componente del jugador.")
        component_count = self._read_u32(process, image_base + PLAYER_COMPONENTS_COUNT_RVA)
        if not 1 <= component_count <= 0x100:
            raise RuntimeError("La tabla de componentes del jugador no está inicializada.")

        component_index_base = self._read_u64(
            process, image_base + PLAYER_COMPONENT_INDEX_BASE_RVA
        )
        component_info_base = self._read_u64(
            process, image_base + PLAYER_COMPONENT_INFO_BASE_RVA
        )
        if min(component_index_base, component_info_base) < 0x10000:
            raise RuntimeError("Las tablas de componentes del jugador no están inicializadas.")

        character_name = self._read_player_character(
            process,
            component_count,
            component_index_base,
            component_info_base,
            entity_index,
        )
        bank_component_slot = component_count * entity_index + BANK_COMPONENT_ID
        bank_component_index = self._read_u16(
            process, component_index_base + bank_component_slot * 2
        )
        if bank_component_index == 0xFFFF:
            bank_component_index = None

        component_slot = component_count * entity_index + WANTED_COMPONENT_ID
        component_index = self._read_u16(process, component_index_base + component_slot * 2)
        if component_index == 0xFFFF:
            raise RuntimeError("El componente wanted no está disponible en este momento.")

        component_info = self._read_exact(
            process, component_info_base + WANTED_COMPONENT_ID * 0x10, 0x10
        )
        component_array, component_stride = struct.unpack("<QQ", component_info)
        if component_array < 0x10000 or not 1 <= component_stride <= 0x40000:
            raise RuntimeError("La tabla del componente wanted no es válida.")

        component = component_array + component_stride * component_index
        level = self._read_i32(process, component + WANTED_LEVEL_OFFSET)
        points = self._read_i32(process, component + WANTED_POINTS_OFFSET)
        if not 0 <= level <= 6:
            raise RuntimeError(f"El nivel wanted leído está fuera del rango 0–6: {level}.")
        return level, points, character_name, bank_component_index

    def _read_player_character(
        self,
        process,
        component_count: int,
        component_index_base: int,
        component_info_base: int,
        entity_index: int,
    ) -> str | None:
        component_slot = component_count * entity_index + PLAYER_CHARACTER_COMPONENT_ID
        component_index = self._read_u16(process, component_index_base + component_slot * 2)
        if component_index == 0xFFFF:
            return None

        component_info = self._read_exact(
            process, component_info_base + PLAYER_CHARACTER_COMPONENT_ID * 0x10, 0x10
        )
        component_array, component_stride = struct.unpack("<QQ", component_info)
        if (
            component_array < 0x10000
            or PLAYER_CHARACTER_VALUE_OFFSET + 4 > component_stride
        ):
            return None
        component = component_array + component_stride * component_index
        character_value = self._read_u32(process, component + PLAYER_CHARACTER_VALUE_OFFSET)
        return CHARACTER_BY_PLAYER_FIELD_VALUE.get(character_value)

    def _read_exact(self, process, address: int, size: int) -> bytes:
        assert self._kernel32 is not None
        buffer = (ctypes.c_ubyte * size)()
        bytes_read = ctypes.c_size_t()
        ok = self._kernel32.ReadProcessMemory(
            process,
            ctypes.c_void_p(address),
            buffer,
            size,
            ctypes.byref(bytes_read),
        )
        if not ok or bytes_read.value != size:
            raise self._win_error(f"ReadProcessMemory(0x{address:X}, {size} bytes)")
        return bytes(buffer)

    def _read_u16(self, process, address: int) -> int:
        return struct.unpack("<H", self._read_exact(process, address, 2))[0]

    def _read_u32(self, process, address: int) -> int:
        return struct.unpack("<I", self._read_exact(process, address, 4))[0]

    def _read_i32(self, process, address: int) -> int:
        return struct.unpack("<i", self._read_exact(process, address, 4))[0]

    def _read_u64(self, process, address: int) -> int:
        return struct.unpack("<Q", self._read_exact(process, address, 8))[0]

    def _win_error(self, action: str) -> OSError:
        return OSError(f"{action}: {ctypes.WinError(ctypes.get_last_error())}")


def star_bar(level: int) -> str:
    level = max(0, min(6, int(level)))
    return "★" * level + "☆" * (6 - level)


def pursuit_minutes(started_at: float, now: float | None = None) -> int:
    """Return an approximate elapsed-minute count, starting at one minute."""
    elapsed = max(0, int((time.time() if now is None else now) - started_at))
    return elapsed // 60 + 1
