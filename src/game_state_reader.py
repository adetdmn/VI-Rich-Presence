from __future__ import annotations

import ctypes
import math
import struct
import sys
import time
from ctypes import wintypes


PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
MEM_COMMIT = 0x1000
PAGE_NOACCESS = 0x01
PAGE_GUARD = 0x100

# Fingerprint and offsets recovered from the trainer's version check and
# wanted-component lookup. The live reads below target Vodka's game image.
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
# Game Master uses separate fields for the controlled player and actor
# entities. The latter identifies the follower entities.
COMPANION_CHARACTER_VALUE_OFFSET = 0x318
CHARACTER_BY_PLAYER_FIELD_VALUE = {0x1: "Jason", 0x0: "Lucía"}
PLAYER_POSITION_COMPONENT_ID = 3
PLAYER_POSITION_OFFSET = 0x24
ENTITY_LIMIT = 0x20000
COMPANION_DISTANCE_LIMIT = 500.0
CHARACTER_SCAN_INTERVAL = 10.0
# Game Master stores the bank value in component 37, pool entry 0x4000,
# field 0x10F4. Resolve the component pool at runtime so ASLR/session changes
# do not invalidate the address. A controlled 295221 -> 296221 change verified
# this field in the current Game Master session.
BANK_COMPONENT_ID = 37
BANK_COMPONENT_INDEX = 0x4000
BANK_BALANCE_OFFSET = 0x10F4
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
    """Reads wanted level and pause state from Game Master inside Vodka."""

    def __init__(self) -> None:
        self._image_cache: dict[int, tuple[int, int]] = {}
        self._last_scan_at: dict[int, float] = {}
        self._character_scan_cache: dict[int, tuple[float, str, bool]] = {}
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
            self._character_scan_cache.clear()
        else:
            self._image_cache.pop(pid, None)
            self._last_scan_at.pop(pid, None)
            self._character_scan_cache.pop(pid, None)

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
                if len(candidates) != 1:
                    return None
                image = candidates[0]
                self._image_cache[int(pid)] = image

            image_base, image_size = image
            try:
                level, points, character_name = self._read_player_wanted(
                    process, image_base, image_size, int(pid)
                )
                if PAUSE_STATE_RVA + 4 > image_size:
                    raise RuntimeError("El RVA del estado de pausa está fuera de Game Master.")
                pause_state = self._read_u32(process, image_base + PAUSE_STATE_RVA)
                bank_balance = self._read_bank_balance(process, image_base)
                return level, points, pause_state == PAUSED_STATE_VALUE, bank_balance, character_name
            except OSError:
                self.clear_cache(int(pid))
                raise
        finally:
            self._kernel32.CloseHandle(process)

    def _read_bank_balance(self, process, image_base: int) -> int | None:
        try:
            component_info_base = self._read_u64(
                process, image_base + PLAYER_COMPONENT_INFO_BASE_RVA
            )
            if component_info_base < 0x10000:
                return None
            component_array, component_stride = struct.unpack(
                "<QQ",
                self._read_exact(
                    process,
                    component_info_base + BANK_COMPONENT_ID * 0x10,
                    0x10,
                ),
            )
            if (
                component_array < 0x10000
                or component_stride < BANK_BALANCE_OFFSET + 4
            ):
                return None
            balance_address = (
                component_array
                + BANK_COMPONENT_INDEX * component_stride
                + BANK_BALANCE_OFFSET
            )
            balance = self._read_u32(process, balance_address)
        except (OSError, struct.error):
            return None
        if 0 <= balance <= MAX_BANK_BALANCE:
            return balance
        return None

    def _find_game_image(self, process) -> list[tuple[int, int]]:
        assert self._kernel32 is not None
        candidates: list[tuple[int, int]] = []
        visited: set[int] = set()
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
                image_size = self._pe_image_size(process, allocation_base)
                if image_size is not None:
                    candidates.append((allocation_base, image_size))

            next_cursor = base + region_size
            if next_cursor <= cursor:
                break
            cursor = next_cursor

        return candidates

    def _pe_image_size(self, process, base: int) -> int | None:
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
            if timestamp != GAME_PE_TIMESTAMP or not 0x1000 < image_size < 0x40000000:
                return None
            return image_size
        except (OSError, struct.error, ValueError):
            return None

    def _read_player_wanted(
        self, process, image_base: int, image_size: int, pid: int
    ) -> tuple[int, int, str | None]:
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
        if character_name:
            cached_party = self._character_scan_cache.get(pid)
            now = time.monotonic()
            if (
                cached_party
                and cached_party[1] == character_name
                and now - cached_party[0] < CHARACTER_SCAN_INTERVAL
            ):
                has_companion = cached_party[2]
            else:
                try:
                    has_companion = self._has_nearby_companion(
                        process,
                        component_count,
                        component_index_base,
                        component_info_base,
                        entity_index,
                        character_name,
                    )
                except (OSError, struct.error, ValueError):
                    has_companion = False
                self._character_scan_cache[pid] = (now, character_name, has_companion)
            if has_companion:
                companion_name = "Lucía" if character_name == "Jason" else "Jason"
                character_name = f"{character_name} & {companion_name}"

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
        return level, points, character_name

    def _has_nearby_companion(
        self,
        process,
        component_count: int,
        component_index_base: int,
        component_info_base: int,
        active_entity_index: int,
        active_character: str,
    ) -> bool:
        table = self._read_exact(
            process,
            component_index_base,
            component_count * ENTITY_LIMIT * 2,
        )
        active_row = component_count * active_entity_index
        active_position_index = struct.unpack_from(
            "<H", table, (active_row + PLAYER_POSITION_COMPONENT_ID) * 2
        )[0]
        if active_position_index == 0xFFFF:
            return False

        character_info = self._read_exact(
            process,
            component_info_base + PLAYER_CHARACTER_COMPONENT_ID * 0x10,
            0x10,
        )
        character_array, character_stride = struct.unpack("<QQ", character_info)
        position_info = self._read_exact(
            process,
            component_info_base + PLAYER_POSITION_COMPONENT_ID * 0x10,
            0x10,
        )
        position_array, position_stride = struct.unpack("<QQ", position_info)
        if (
            character_array < 0x10000
            or character_stride < COMPANION_CHARACTER_VALUE_OFFSET + 4
            or position_array < 0x10000
            or position_stride < PLAYER_POSITION_OFFSET + 12
        ):
            return False

        active_position = struct.unpack(
            "<3f",
            self._read_exact(
                process,
                position_array + active_position_index * position_stride + PLAYER_POSITION_OFFSET,
                12,
            ),
        )
        companion_name = "Lucía" if active_character == "Jason" else "Jason"
        companion_value = next(
            value for value, name in CHARACTER_BY_PLAYER_FIELD_VALUE.items()
            if name == companion_name
        )
        character_values: dict[int, int] = {}
        position_values: dict[int, tuple[float, float, float]] = {}

        for entity_index in range(ENTITY_LIMIT):
            if entity_index == active_entity_index:
                continue
            row = component_count * entity_index
            character_index = struct.unpack_from(
                "<H", table, (row + PLAYER_CHARACTER_COMPONENT_ID) * 2
            )[0]
            position_index = struct.unpack_from(
                "<H", table, (row + PLAYER_POSITION_COMPONENT_ID) * 2
            )[0]
            if character_index == 0xFFFF or position_index == 0xFFFF:
                continue

            value = character_values.get(character_index)
            if value is None:
                try:
                    value = self._read_u32(
                        process,
                        character_array + character_index * character_stride + COMPANION_CHARACTER_VALUE_OFFSET,
                    )
                except OSError:
                    continue
                character_values[character_index] = value
            if value != companion_value:
                continue

            # A shared position-component index can be a reused ECS alias,
            # so it is not sufficient evidence that the companion is nearby.
            if position_index == active_position_index:
                continue
            position = position_values.get(position_index)
            if position is None:
                try:
                    position = struct.unpack(
                        "<3f",
                        self._read_exact(
                            process,
                            position_array + position_index * position_stride + PLAYER_POSITION_OFFSET,
                            12,
                        ),
                    )
                except OSError:
                    continue
                position_values[position_index] = position
            if all(map(math.isfinite, position)) and math.dist(active_position, position) <= COMPANION_DISTANCE_LIMIT:
                return True

        return False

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
