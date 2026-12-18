"""One independent mpv instance per deck; JSON lines over standard IO."""
import json
import math
import os
import queue
import sys
import threading
import time
from .mpv_api import MPV


def emit(**payload):
    print(json.dumps(payload, ensure_ascii=True, allow_nan=False), flush=True)


def read_commands(commands, stream, wake=lambda: None):
    # Raw OS reads avoid a buffered-stdin lock at interpreter shutdown.
    buffer = b''
    try:
        while True:
            data = os.read(stream.fileno(), 4096)
            if not data: break
            buffer += data
            lines = buffer.split(b'\n'); buffer = lines.pop()
            for line in lines:
                command = line.strip().decode('ascii', 'ignore')
                if command in ('start', 'pause', 'stop', 'quit', 'video-on', 'video-off') or parse_mix(command) is not None:
                    commands.put(command)
                    wake()
                    if command == 'quit': return
    finally:
        commands.put('quit')
        wake()


def parse_mix(command):
    parts = command.split()
    if len(parts) != 2 or parts[0] not in ('gain','mix-start','mix-stop','mix-pause'): return None
    try: value = float(parts[1])
    except ValueError: return None
    if not math.isfinite(value) or not 0 <= value <= 100: return None
    return parts[0], value


def apply_command(player, command):
    mix = parse_mix(command)
    if mix is not None:
        action, volume = mix
        if action in ('mix-pause','mix-stop'):
            if action == 'mix-stop': player.set('volume','0')
            player.set('pause','yes')
            if action == 'mix-stop': player.command('seek','0','absolute+exact')
        player.set('volume', f'{100*(volume/100)**(1/3):.6f}')
        if action == 'mix-start': apply_command(player,'start')
        return
    if command == 'start':
        if player.flag('eof-reached'):
            player.command('seek', '0', 'absolute+exact')
        player.set('pause', 'no')
    elif command == 'pause':
        player.set('pause', 'yes')
    elif command == 'stop':
        player.set('pause', 'yes')
        player.command('seek', '0', 'absolute+exact')


def finite(value):
    return max(0., value) if math.isfinite(value) else 0.


def set_video(player, enabled):
    # A video-only file must retain its timeline even in audio-only mode.
    # Its native surface is hidden by the UI; there is no audio to play.
    if enabled or player.number('aid') > 0:
        player.set('vid', 'auto' if enabled else 'no')


def run(player, source, commands, send=emit, *, video=False, video_enabled=True):
    player.command('loadfile', source, 'replace')
    ready = False; last = None; last_send = 0.
    applied_video = True
    while True:
        event, detail = player.event(.02 if last and last[0] == 'playing' else .25)
        while event:
            if event == 1: return
            if event == 8: ready = True
            if event == 7 and detail:
                reason, error = detail
                if error < 0: player.check(error)
                if reason == 4: raise RuntimeError('Medium konnte nicht wiedergegeben werden.')
                if reason != 0: ready = False
            event, detail = player.event()
        while True:
            try: command = commands.get_nowait()
            except queue.Empty: break
            if command == 'quit': return
            if command in ('video-on', 'video-off'):
                video_enabled = command == 'video-on'
                continue
            if ready:
                try: apply_command(player, command)
                except RuntimeError as exc:
                    if parse_mix(command) is not None: raise
                    send(type='notice', message=str(exc))
        if ready:
            if video and video_enabled != applied_video:
                try: set_video(player, video_enabled)
                except RuntimeError as exc: send(type='notice', message=str(exc))
                applied_video = video_enabled
            eof = player.flag('eof-reached')
            paused = player.flag('pause', True)
            duration = finite(player.number('duration'))
            pos = finite(player.number('time-pos'))
            state = 'ended' if eof else 'paused' if paused else 'playing'
            data = (state, pos, duration)
            now = time.monotonic()
            if data != last and (last is None or state != last[0] or now-last_send >= .035):
                send(type='state', state=state, position=pos, duration=duration)
                last = data; last_send = now


def run_visual(player, source, commands, send=emit, *, start_paused=False):
    """One silent looping picture source; no audio clock or position telemetry."""
    player.command('loadfile', source, 'replace')
    ready = False; desired_pause = start_paused; applied_pause = None
    while True:
        event, detail = player.event(-1.)
        while event:
            if event == 1: return
            if event == 8: ready = True; applied_pause = None
            if event == 7 and detail:
                reason, error = detail
                if error < 0: player.check(error)
                if reason != 0: raise RuntimeError('Dancing_Queen-Video konnte nicht wiedergegeben werden.')
            event, detail = player.event()
        while True:
            try: command = commands.get_nowait()
            except queue.Empty: break
            if command == 'quit': return
            if command in ('start', 'pause'):
                desired_pause = command == 'pause'
        if ready and desired_pause != applied_pause:
            player.set('pause', 'yes' if desired_pause else 'no')
            applied_pause = desired_pause
            send(type='state', state='paused' if desired_pause else 'playing', position=0., duration=0.)


def main():
    player = None
    wake_lock = threading.Lock()
    def wake():
        # mpv_wakeup is thread-safe. The lock prevents use of a destroyed handle.
        with wake_lock:
            if player is not None: player.wake()
    try:
        library, source, wid, mode, enabled = sys.argv[1:]
        commands = queue.Queue()
        player = MPV(library, int(wid), mode != '0', visual=mode == 'visual')
        threading.Thread(target=read_commands, args=(commands, sys.stdin, wake), daemon=True).start()
        if mode == 'visual':
            run_visual(player, source, commands, start_paused=enabled == '0')
        else:
            run(player, source, commands, video=mode == '1', video_enabled=enabled == '1')
        return 0
    except Exception as exc:
        emit(type='error', message=str(exc)); return 1
    finally:
        with wake_lock:
            closing, player = player, None
        if closing: closing.close()


if __name__ == '__main__':
    sys.exit(main())
