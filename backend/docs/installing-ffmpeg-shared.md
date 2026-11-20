# English

## Windows

### 1. Download the Shared Build
1. Navigate to the official [FFmpeg Windows Builds](https://www.gyan.dev/ffmpeg/builds/) page (by **gyan.dev**) or the [BtbN GitHub Releases](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases) page.
2. Locate the **Release Builds** section and download the **full shared** archive:
   - **gyan.dev:** `ffmpeg-release-full-shared.7z`
   - **BtbN:** `ffmpeg-nX.X-latest-win64-gpl-shared-X.X.zip`
3. *(Important)* Ensure the filename includes **`shared`**—static builds do not include the required `.dll` files.

### 2. Extract and Add to System PATH
1. Extract the downloaded archive using 7-Zip or WinRAR, rename the root folder to `ffmpeg`, and move it to `C:\ffmpeg`.
2. Verify that `C:\ffmpeg\bin` contains both the executables (`ffmpeg.exe`, `ffprobe.exe`) **and** the `.dll` files (`avcodec-*.dll`, `avformat-*.dll`, etc.).
3. Open the Start Menu, search for **Edit the system environment variables**, and click **Environment Variables...**.
4. Under **System variables**, select **Path**, click **Edit...**, click **New**, and add:
   ```text
   C:\ffmpeg\bin
   ```
5. Click **OK** across all dialogs to save.

> **Alternative (Winget):** Run `winget install --id Gyan.FFmpeg.Shared` in an elevated terminal.

## macOS

Homebrew compiles FFmpeg with `--enable-shared` by default, installing the `.dylib` files directly into your system's library directory.

### 1. Install via Homebrew
1. Open **Terminal** and run:
   ```bash
   brew install ffmpeg
   ```
   *(If you need specific non-free codecs or legacy versions like `ffmpeg@6` or `ffmpeg@7`, install the corresponding formula: `brew install ffmpeg@7`.)*

### 2. Configure Library Paths (If Using Keg-Only Versions or Apple Silicon)
If you installed a versioned formula (e.g., `ffmpeg@7`) or need third-party tools to locate the `.dylib` files, export the library path in your shell profile (`~/.zshrc` or `~/.bash_profile`):

```bash
# For standard Apple Silicon Homebrew installations
export DYLD_LIBRARY_PATH="/opt/homebrew/lib:\$DYLD_LIBRARY_PATH"
export PKG_CONFIG_PATH="/opt/homebrew/lib/pkgconfig:\$PKG_CONFIG_PATH"
```
Reload your shell configuration with `source ~/.zshrc`.

## Linux (Ubuntu / Debian)

Standard system package repositories (`apt`) build FFmpeg using shared libraries by default, separating the runtime libraries from the development headers.

### 1. Install FFmpeg and Shared Development Libraries
1. Update your package index and install `ffmpeg` along with the shared library development packages:
   ```bash
   sudo apt update
   sudo apt install -y ffmpeg libavcodec-dev libavformat-dev libavutil-dev libswscale-dev libavdevice-dev
   ```
   *(Note: Installing `libav*-dev` ensures both the `.so` runtime shared objects and header files are available for building/linking extensions.)*

### 2. Refresh the Shared Library Cache
1. Run `ldconfig` to update the system's dynamic linker bindings:
   ```bash
   sudo ldconfig
   ```
2. *(Optional)* If you compiled FFmpeg from source with `./configure --enable-shared`, ensure `/usr/local/lib` is registered in `/etc/ld.so.conf.d/` before running `sudo ldconfig`.

## Alternative Installation Guide
Alternatively, refer to this ffmpeg installation guide for generic instructions on installing ffmpeg https://github.com/oop7/ffmpeg-install-guide.
Follow the guide and install the **shared build**.

## Verification (All Platforms)
Open a **new** terminal window and run:
```bash
ffmpeg -version
```
Confirm that **`--enable-shared`** appears in the `configuration:` flags output.

# 日本語

## Windows

### 1. 共有ビルドをダウンロードする
1. 公式の [FFmpeg Windows ビルド](https://www.gyan.dev/ffmpeg/builds/) ページ（**gyan.dev** 提供）または [BtbN GitHub リリース](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases) ページにアクセスします。
2. **Release Builds** セクションを見つけ、**full shared** アーカイブをダウンロードします：
   - **gyan.dev:** `ffmpeg-release-full-shared.7z`
   - **BtbN:** `ffmpeg-nX.X-latest-win64-gpl-shared-X.X.zip`
3. *(重要)* ファイル名に **`shared`** が含まれていることを確認してください。静的ビルドには、必要な `.dll` ファイルが含まれていません。

### 2. 解凍してシステムの PATH に追加する
1. 7-Zip または WinRAR を使用してダウンロードしたアーカイブを解凍し、ルートフォルダの名前を `ffmpeg` に変更して、`C:\ffmpeg` に移動します。
2. `C:\ffmpeg\bin` ディレクトリに、実行ファイル（`ffmpeg.exe`、`ffprobe.exe`）**および** `.dll` ファイル（`avcodec-*.dll`、`avformat-*.dll` など）の両方が含まれていることを確認してください。
3. スタートメニューを開き、**「システム環境変数の編集」**を検索して、**「環境変数...」**をクリックします。
4. **「システム変数」**の下で、**「Path」**を選択し、**「編集...」**をクリックして、**「新規」**をクリックし、以下を追加します：
   ```text
   C:\ffmpeg\bin
   ```
5. すべてのダイアログで **OK** をクリックして保存します。

> **別の方法 (Winget):** 管理者権限で起動したターミナルで `winget install --id Gyan.FFmpeg.Shared` を実行します。

## macOS

Homebrew はデフォルトで `--enable-shared` オプションを指定して FFmpeg をコンパイルし、`.dylib` ファイルをシステムのライブラリディレクトリに直接インストールします。

### 1. Homebrew 経由でのインストール
1. **ターミナル**を開き、以下を実行します：
   ```bash
   brew install ffmpeg
   ```
   *(特定の非フリーコーデックや、`ffmpeg@6` や `ffmpeg@7` などのレガシーバージョンが必要な場合は、対応するフォーミュラをインストールしてください：`brew install ffmpeg@7`。)*

### 2. ライブラリパスの設定（Keg-Only バージョンを使用する場合、または Apple Silicon を使用している場合）
バージョン指定のフォーミュラ（例: `ffmpeg@7`）をインストールした場合、または `.dylib` ファイルを見つけるためにサードパーティ製ツールが必要な場合は、シェルプロファイル（`~/.zshrc` または `~/.bash_profile`）でライブラリパスをエクスポートしてください：

```bash
# 標準的な Apple Silicon Homebrew インストールの場合
export DYLD_LIBRARY_PATH="/opt/homebrew/lib:\$DYLD_LIBRARY_PATH"
export PKG_CONFIG_PATH="/opt/homebrew/lib/pkgconfig:\$PKG_CONFIG_PATH"
```
`source ~/.zshrc` を実行して、シェル設定を再読み込みしてください。

## Linux (Ubuntu / Debian)

標準のシステムパッケージリポジトリ (`apt`) では、デフォルトで FFmpeg が共有ライブラリを使用してビルドされ、ランタイムライブラリと開発用ヘッダーが分離されています。

### 1. FFmpeg と共有開発用ライブラリのインストール
1. パッケージインデックスを更新し、`ffmpeg` と共有ライブラリの開発用パッケージをインストールします：
   ```bash
   sudo apt update
   sudo apt install -y ffmpeg libavcodec-dev libavformat-dev libavutil-dev libswscale-dev libavdevice-dev
   ```
   *(注: `libav*-dev` をインストールすることで、拡張機能のビルドやリンクに `.so` 形式のランタイム共有オブジェクトとヘッダーファイルの両方が利用可能になります。)*

### 2. 共有ライブラリキャッシュを更新する
1. `ldconfig` を実行して、システムの動的リンカーのバインディングを更新します：
   ```bash
   sudo ldconfig
   ```
2. *(オプション)* `./configure --enable-shared` オプションを指定して FFmpeg をソースからコンパイルした場合は、`sudo ldconfig` を実行する前に、`/usr/local/lib` が `/etc/ld.so.conf.d/` に登録されていることを確認してください。

## 別のインストールガイド
あるいは、ffmpegのインストールに関する一般的な手順については、こちらのffmpegインストールガイドを参照してください：https://github.com/oop7/ffmpeg-install-guide。
ガイドに従って、**共有ビルド**をインストールしてください。

## 確認 (すべてのプラットフォーム)
**新しい** ターミナルウィンドウを開き、以下を実行します:
```bash
ffmpeg -version
```
`configuration:` フラグの出力に **`--enable-shared`** が表示されていることを確認してください。