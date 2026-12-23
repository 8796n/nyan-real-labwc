# nyan-real-labwc

A small patch for labwc, the Raspberry Pi OS desktop compositor, that lets a program read where each window is.
Audio Wall in [nyan Real / Spatial Wall](https://support.nyanreal.jp/spatial-wall/en/) uses it to play sound from the position of the window.

日本語: [README.md](README.md)

> **Unofficial.** Not affiliated with the labwc, Raspberry Pi or Debian projects.
> Please report problems with the patched labwc in this repository's Issues, not to those projects.

## Do I need it?

Spatial Wall works without it. The only difference is where Audio Wall places the sound.

| labwc | Sound comes from |
|---|---|
| Official | the centre of the screen the window is on |
| With this patch | the window itself |

labwc is what your desktop runs on. Read "Going back" below before you replace it.

## Supported version

- `labwc 0.20.2-1~bpo13+1` on Raspberry Pi OS (trixie, 64-bit)

It does not apply to other versions: `build.sh` stops if the hashes of the official source differ.

## What it adds

- One private Wayland protocol, [`nyan_window_position_v1`](protocol/nyan-window-position-v1.xml).
- It is active only when labwc starts with `LABWC_NYAN_WINDOW_POSITION=1` in its environment.
- It reports the position, size, application ID and process ID of each visible window, and which one is active.
  It never reports window titles, screen contents or input, and it cannot move windows.
- While it is active, other programs in the same desktop session can read this too. Programs that labwc recognises as
  sandboxed (such as Flatpak apps) cannot.

Rendering, input and window placement are unchanged.

## Build

```sh
sudo apt install build-essential devscripts curl
./build.sh build
```

This downloads the official source, applies the patch, and writes the `.deb` and its source package (`.dsc` and others)
to `build/`. It installs nothing. If development packages are missing, it names them and stops.

To test it in a separate, invisible labwc, without touching your desktop:

```sh
sudo apt install qt6-base-dev qt6-wayland libwayland-dev wlr-randr
tests/test_position.py build/labwc/debian/labwc/usr/bin/labwc
```

## Install

```sh
sudo apt install ./build/labwc_0.20.2-1~bpo13+1+nyanaudio1_arm64.deb
mkdir -p ~/.config/labwc
echo 'LABWC_NYAN_WINDOW_POSITION=1' >> ~/.config/labwc/environment
```

Save your work, then log out and log in again.

## Going back

```sh
sudo apt install --allow-downgrades 'labwc=0.20.2-1~bpo13+1'
```

Remove the `LABWC_NYAN_WINDOW_POSITION=1` line from `~/.config/labwc/environment`, then log in again.

If the desktop does not appear, switch to a text console with Ctrl+Alt+F2, or log in over SSH, and run the same command.
If apt cannot find that version, `apt-cache policy labwc` lists the official versions you can install.

## OS updates

When a newer official labwc comes out, a normal update replaces this one. Nothing breaks, but sound goes back to the
centre of the screen. We do not recommend `apt-mark hold`, because it also blocks security updates.

## License

- The code that goes into labwc (`src/`, `build.sh`) and the resulting labwc: GPL-2.0-only ([LICENSE](LICENSE))
- The protocol definition (`protocol/`) and the tests (`tests/`): MIT ([LICENSE.MIT](LICENSE.MIT))

labwc is the work of the [labwc project](https://github.com/labwc/labwc).
