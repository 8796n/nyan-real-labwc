#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Checks the reported positions in a private, headless labwc.

Usage: test_position.py PATH_TO_LABWC
The running desktop is not touched.
"""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time

REPO = Path(__file__).resolve().parents[1]


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def build(root):
    def flags(package):
        return shlex.split(subprocess.check_output(
            ['pkg-config', '--cflags', '--libs', package], text=True))

    protocol = REPO / 'protocol/nyan-window-position-v1.xml'
    header, code = root / 'nyan-window-position-v1-client.h', root / 'protocol.c'
    reader, window = root / 'snapshot', root / 'window'
    subprocess.run(['wayland-scanner', 'client-header', protocol, header], check=True)
    subprocess.run(['wayland-scanner', 'private-code', protocol, code], check=True)
    subprocess.run(['cc', f'-I{root}', REPO / 'tests/snapshot.c', code, '-o', reader,
                    *flags('wayland-client')], check=True)
    subprocess.run(['c++', '-std=c++17', '-fPIC', REPO / 'tests/window.cpp', '-o', window,
                    *flags('Qt6Widgets')], check=True)
    return reader, window


def check(labwc, root, reader, window, enabled):
    runtime, config = root / f'runtime-{enabled}', root / f'config-{enabled}'
    runtime.mkdir(mode=0o700)
    config.mkdir()
    (config / 'autostart').write_text('#!/bin/sh\n')

    # Opening the window "mover" moves and resizes the window "a".
    def rules(x, width):
        (config / 'rc.xml').write_text(f'''<labwc_config><windowRules>
 <windowRule identifier="a"><action name="MoveTo" x="100" y="100"/></windowRule>
 <windowRule identifier="b"><action name="MoveTo" x="1500" y="100"/></windowRule>
 <windowRule identifier="mover"><action name="ForEach"><query identifier="a"/><then>
  <action name="MoveTo" x="{x}" y="120"/><action name="ResizeTo" width="{width}" height="200"/>
 </then></action></windowRule>
</windowRules></labwc_config>''')

    rules(100, 300)
    env = dict(os.environ, XDG_RUNTIME_DIR=str(runtime), XDG_CONFIG_HOME=str(root / 'none'),
               XDG_CONFIG_DIRS=str(root / 'none'), WLR_BACKENDS='headless',
               WLR_HEADLESS_OUTPUTS='2', WLR_RENDERER='pixman', WLR_LIBINPUT_NO_DEVICES='1',
               LABWC_NYAN_WINDOW_POSITION='1' if enabled else '0',
               DBUS_SESSION_BUS_ADDRESS='unix:path=/dev/null')
    for name in ('WAYLAND_DISPLAY', 'DISPLAY', 'LABWC_PID', 'XAUTHORITY'):
        env.pop(name, None)
    processes = []
    log_path = root / f'log-{enabled}'
    with log_path.open('w') as log:
        def spawn(*command):
            processes.append(subprocess.Popen(command, env=env, stdout=log, stderr=log))
            return processes[-1]

        def snapshot():
            result = subprocess.run([reader], env=env, text=True, capture_output=True, timeout=5)
            assert result.returncode == 0, result
            rows = (line.split('\t') for line in result.stdout.splitlines())
            return {row[6]: dict(zip(('pid', 'x', 'y', 'width', 'height', 'active'),
                                     map(int, row))) for row in rows}

        def wait_for(label, predicate):
            until = time.monotonic() + 8
            while not predicate(current := snapshot()):
                assert time.monotonic() < until, (label, current, log_path.read_text()[-2000:])
                time.sleep(.05)
            print(f'PASS {label}', flush=True)
            return current

        try:
            compositor = spawn(labwc, '-C', config)
            until = time.monotonic() + 8
            while not (sockets := [p for p in runtime.glob('wayland-*') if p.suffix != '.lock']):
                assert compositor.poll() is None and time.monotonic() < until, log_path.read_text()
                time.sleep(.05)
            env.update(WAYLAND_DISPLAY=sockets[0].name, LABWC_PID=str(compositor.pid))
            if not enabled:
                assert subprocess.run([reader], env=env, timeout=5).returncode == 77
                print('PASS not offered unless enabled', flush=True)
                return
            # Without fixed positions, labwc itself moves windows to another
            # screen when it reloads its settings.
            subprocess.run(['wlr-randr', '--output', 'HEADLESS-1', '--pos', '0,0',
                            '--output', 'HEADLESS-2', '--pos', '1280,0'],
                           env=env, check=True, timeout=5)
            wait_for('no windows', lambda w: w == {})
            a, b = spawn(window, 'a'), spawn(window, 'b')
            first = wait_for('two windows', lambda w: w.keys() == {'a', 'b'} and
                             w['a']['x'] < 200 and w['b']['x'] > 1400)
            assert (first['a']['pid'], first['b']['pid']) == (a.pid, b.pid), first
            border = first['a']['x'] - 100
            for x, width in ((200, 300), (1600, 300), (1750, 400), (600, 400)):
                rules(x, width)
                subprocess.run([labwc, '--reconfigure'], env=env, check=True, timeout=5)
                mover = spawn(window, 'mover')
                current = wait_for(f'moved to x={x}, width={width}', lambda w: 'mover' in w and
                                   (w['a']['x'], w['a']['width']) == (x + border, width))
                assert current['b']['x'] == first['b']['x'], current
                stop(mover)
                wait_for('helper closed', lambda w: 'mover' not in w)
            stop(a)
            wait_for('one window closed', lambda w: w.keys() == {'b'})
            stop(b)
            wait_for('all windows closed', lambda w: w == {})
            assert compositor.poll() is None
        finally:
            for process in reversed(processes):
                stop(process)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    labwc = Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='labwc-position-') as folder:
        root = Path(folder)
        tools = build(root)
        for enabled in (0, 1):
            check(labwc, root, *tools, enabled)


if __name__ == '__main__':
    main()
