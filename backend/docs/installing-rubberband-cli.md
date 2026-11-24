# English

## macOS
Install the binary using **Homebrew**:
```bash
brew install rubberband
```

## Linux (Debian/Ubuntu)
Install the command-line utility via **apt**:
```bash
sudo apt-get update
sudo apt-get install rubberband-cli
```

## Windows
Windows setup requires downloading the binary and manually linking it to your system environment path:

1. **Download:** Go to the [Official Breakfast Quay Release Page](https://breakfastquay.com/rubberband/) and download the Windows executable for the Rubber Band utility program (`rubberband-*.zip`).
2. **Extract:** Unzip the contents to a permanent directory on your PC (e.g., `C:\Program Files\rubberband`).
3. **Configure Path:**
   * Open the Start Menu, type **"Edit the system environment variables"**, and press Enter.
   * Click the **Environment Variables...** button at the bottom right.
   * Under *System variables*, select **Path** and click **Edit...**.
   * Click **New** and paste the exact path to the folder containing `rubberband.exe` (e.g., `C:\Program Files\rubberband`).
   * Click **OK** to save and exit all windows.
4. **Restart:** Close and reopen your terminal or IDE (VS Code, PyCharm, etc.) for the changes to take effect.

## Verifying the Installation

To verify that the system wrapper can find the tool, open a fresh terminal or command prompt window and run:

```bash
rubberband --version
```

If successful, the tool will print its version data and configuration options instead of a `"command not found"` error.

# 日本語
## macOS
**Homebrew** を使用してバイナリをインストールします。
```bash
brew install rubberband
```

## Linux (Debian/Ubuntu)
**apt** を使用してコマンドラインユーティリティをインストールします。
```bash
sudo apt-get update
sudo apt-get install rubberband-cli
```

## Windows
Windows 環境でセットアップするには、バイナリをダウンロードし、システム環境変数のパス（Path）に手動で追加する必要があります。

1. **ダウンロード:** [Breakfast Quay 公式リリースページ](https://breakfastquay.com/rubberband/) にアクセスし、Rubber Band ユーティリティプログラムの Windows 用実行ファイル（`rubberband-*.zip`）をダウンロードします。
2. **展開:** PC 上の任意の永続的なディレクトリ（例: `C:\Program Files\rubberband`）にファイルを解凍します。
3. **パスの設定:**
* スタートメニューを開き、「システム環境変数の編集 (Edit the system environment variables)」と入力して Enter キーを押します。
* 右下の「環境変数 (Environment Variables...)」ボタンをクリックします。
* 「システム環境変数 (System variables)」セクションから「Path」を選択し、「編集 (Edit...)」をクリックします。 * **[新規]** をクリックし、`rubberband.exe` が含まれるフォルダーへの正確なパス（例: `C:\Program Files\rubberband`）を貼り付けます。
* **[OK]** をクリックして保存し、すべてのウィンドウを閉じます。
4. **再起動:** 変更を反映させるため、ターミナルや IDE（VS Code、PyCharm など）を一度閉じてから、再度開き直してください。


## インストールの確認

システムラッパーがツールを正しく認識できているか確認するには、新しいターミナルまたはコマンドプロンプトのウィンドウを開き、以下のコマンドを実行してください。

```bash
rubberband --version
```

正常に設定されていれば、「command not found（コマンドが見つかりません）」といったエラーは表示されず、ツールのバージョン情報や設定オプションが出力されます。