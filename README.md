# nyan-real-labwc

Raspberry Pi OS のデスクトップ（labwc）に、「どの窓がどこにあるか」を読み取るための小さな機能を足すパッチです。
[nyan Real / Spatial Wall](https://github.com/8796n/nyan-real-support) の Audio Wall が、音を窓の位置から鳴らすために使います。

English: [README.en.md](README.en.md)

> **非公式です。** labwc、Raspberry Pi、Debian の各プロジェクトとは関係ありません。
> このパッチを当てた labwc の不具合は、各プロジェクトではなく、このリポジトリの Issues へお願いします。

## 必要ですか？

入れなくても Spatial Wall は使えます。変わるのは、Audio Wall の音が出る場所だけです。

| labwc | 音の出る場所 |
|---|---|
| 公式のまま | 窓のある画面の真ん中 |
| このパッチ入り | 窓のある場所 |

labwc はデスクトップの土台です。入れ替える前に、下の「元に戻す」を読んでおいてください。

## 対象

- Raspberry Pi OS（trixie、64bit）の `labwc 0.20.2-1~bpo13+1`

ほかの版には使えません。`build.sh` は、公式のソースのハッシュが違うと止まります。

## 足すもの

- 専用の Wayland プロトコル [`nyan_window_position_v1`](protocol/nyan-window-position-v1.xml) を 1 つ足します。
- 環境変数 `LABWC_NYAN_WINDOW_POSITION=1` を付けて labwc を起動した時だけ働きます。
- 渡すのは、表示中の窓の位置、大きさ、アプリの ID、プロセス番号、操作中の窓かどうかです。
  窓のタイトル、画面の中身、入力は渡しません。窓を動かす機能もありません。
- 有効にすると、同じデスクトップで動くほかのアプリも、この情報を読めます。labwc がサンドボックスと見分けたアプリ
  （Flatpak など）には見せません。

描画、入力、窓の配置の動きは変えていません。

## ビルド

```sh
sudo apt install build-essential devscripts curl
./build.sh build
```

公式のソースを取得してパッチを当て、`build/` に `.deb` とソースパッケージ（`.dsc` ほか）を作ります。
インストールはしません。足りない開発用パッケージがあると、名前を表示して止まります。

試すには（今のデスクトップには触れず、見えない別の labwc の中で動かします）：

```sh
sudo apt install qt6-base-dev qt6-wayland libwayland-dev wlr-randr
tests/test_position.py build/labwc/debian/labwc/usr/bin/labwc
```

## 入れる

```sh
sudo apt install ./build/labwc_0.20.2-1~bpo13+1+nyanaudio1_arm64.deb
mkdir -p ~/.config/labwc
echo 'LABWC_NYAN_WINDOW_POSITION=1' >> ~/.config/labwc/environment
```

作業中の物を保存してから、ログアウトしてログインし直すと有効になります。

## 元に戻す

```sh
sudo apt install --allow-downgrades 'labwc=0.20.2-1~bpo13+1'
```

`~/.config/labwc/environment` の `LABWC_NYAN_WINDOW_POSITION=1` の行を消し、ログインし直します。

デスクトップが出なくなった時は、Ctrl+Alt+F2 で文字だけの画面に切り替えるか、SSH でログインして、同じコマンドを実行してください。
その版が見つからないと出た時は、`apt-cache policy labwc` で、入れられる公式の版を確かめられます。

## OS の更新

公式の新しい labwc が出ると、通常の更新で公式の版に置き換わります。壊れはしませんが、音は「窓のある画面の真ん中」に戻ります。
安全のための更新も止まってしまうので、`apt-mark hold` で版を固定するのは勧めません。

## ライセンス

- labwc に組み込む部分（`src/`、`build.sh`）と、できた labwc：GPL-2.0-only（[LICENSE](LICENSE)）
- プロトコルの定義（`protocol/`）と試験（`tests/`）：MIT（[LICENSE.MIT](LICENSE.MIT)）

labwc は [labwc プロジェクト](https://github.com/labwc/labwc)の著作物です。
