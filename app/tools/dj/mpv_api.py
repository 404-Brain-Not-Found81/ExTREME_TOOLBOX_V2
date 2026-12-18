"""Minimal libmpv client ABI, used exclusively by the isolated deck process."""
import ctypes as C
import os
from pathlib import Path


class Event(C.Structure):
    _fields_ = [('event_id', C.c_int), ('error', C.c_int), ('reply_userdata', C.c_uint64), ('data', C.c_void_p)]


class EndFile(C.Structure):
    _fields_ = [('reason', C.c_int), ('error', C.c_int)]


class MPV:
    def __init__(self, library, wid, video, *, visual=False):
        path = Path(library).resolve(strict=True)
        self.directory = os.add_dll_directory(str(path.parent)) if os.name == 'nt' else None
        self.handle = None
        try:
            self.lib = C.CDLL(str(path))
            self._bind('mpv_client_api_version', C.c_ulong, [])
            if self.lib.mpv_client_api_version() >> 16 != 2:
                raise RuntimeError('libmpv Client-API 2 erforderlich.')
            self._bind('mpv_create', C.c_void_p, [])
            self._bind('mpv_initialize', C.c_int, [C.c_void_p])
            self._bind('mpv_terminate_destroy', None, [C.c_void_p])
            self._bind('mpv_set_option_string', C.c_int, [C.c_void_p, C.c_char_p, C.c_char_p])
            self._bind('mpv_set_property_string', C.c_int, [C.c_void_p, C.c_char_p, C.c_char_p])
            self._bind('mpv_get_property', C.c_int, [C.c_void_p, C.c_char_p, C.c_int, C.c_void_p])
            self._bind('mpv_command', C.c_int, [C.c_void_p, C.POINTER(C.c_char_p)])
            self._bind('mpv_wait_event', C.POINTER(Event), [C.c_void_p, C.c_double])
            self._bind('mpv_wakeup', None, [C.c_void_p])
            self._bind('mpv_error_string', C.c_char_p, [C.c_int])
            self.handle = self.lib.mpv_create()
            if not self.handle: raise RuntimeError('mpv_create fehlgeschlagen.')
            options = {'config':'no', 'terminal':'no', 'input-default-bindings':'no',
                       'input-vo-keyboard':'no', 'osc':'no', 'idle':'yes', 'pause':'yes',
                       'keep-open':'yes', 'cache':'no', 'audio-display':'no', 'aid':'1',
                       'volume':'100', 'audio-exclusive':'no'}
            if video:
                options.update({'wid':str(wid), 'hwdec':'auto-safe', 'cursor-autohide':'no'})
            else:
                options['vid'] = 'no'
            if visual:
                options.update({'aid':'no', 'mute':'yes', 'volume':'0', 'sid':'no',
                                'loop-file':'inf', 'keep-open':'no'})
            for name, value in options.items():
                self.check(self.lib.mpv_set_option_string(self.handle, name.encode(), value.encode()))
            self.check(self.lib.mpv_initialize(self.handle))
        except BaseException:
            self.close(); raise

    def _bind(self, name, result, args):
        fn = getattr(self.lib, name); fn.restype = result; fn.argtypes = args

    def check(self, code):
        if code < 0:
            raise RuntimeError(self.lib.mpv_error_string(code).decode('utf-8', 'replace'))

    def command(self, *args):
        vector = (C.c_char_p * (len(args)+1))(*(str(a).encode('utf-8') for a in args), None)
        self.check(self.lib.mpv_command(self.handle, vector))

    def set(self, name, value):
        self.check(self.lib.mpv_set_property_string(self.handle, name.encode(), str(value).encode()))

    def number(self, name, default=0.):
        value = C.c_double()
        return value.value if self.lib.mpv_get_property(self.handle, name.encode(), 5, C.byref(value)) >= 0 else default

    def flag(self, name, default=False):
        value = C.c_int()
        return bool(value.value) if self.lib.mpv_get_property(self.handle, name.encode(), 3, C.byref(value)) >= 0 else default

    def event(self, timeout=0.):
        event = self.lib.mpv_wait_event(self.handle, timeout).contents
        detail = None
        if event.event_id == 7 and event.data:
            end = C.cast(event.data, C.POINTER(EndFile)).contents
            detail = (end.reason, end.error)
        return event.event_id, detail

    def wake(self):
        self.lib.mpv_wakeup(self.handle)

    def close(self):
        if self.handle:
            handle, self.handle = self.handle, None
            self.lib.mpv_terminate_destroy(handle)
        if self.directory:
            self.directory.close(); self.directory = None
