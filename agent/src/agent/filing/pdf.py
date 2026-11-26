import asyncio
import os
import signal
import tempfile
from pathlib import Path

CONVERT_TIMEOUT_SECONDS = 60


class PdfConversionError(Exception):
    """Excel を PDF にできなかった。メッセージはそのまま進捗カードに出す。"""


async def convert_to_pdf(
    xlsx: bytes,
    soffice: str = "soffice",
    timeout_seconds: float = CONVERT_TIMEOUT_SECONDS,
) -> bytes:
    """Excel を LibreOffice（headless）で PDF にする。

    Args:
        xlsx (bytes): Excel（.xlsx）の中身。
        soffice (str): LibreOffice のコマンド。テストで差し替える。
        timeout_seconds (float): 変換を待つ時間の上限。

    Returns:
        bytes: PDF の中身。

    Raises:
        PdfConversionError: 変換に失敗したとき。
    """
    with tempfile.TemporaryDirectory() as workdir:
        source = Path(workdir) / "certificate.xlsx"
        source.write_bytes(xlsx)
        process = await asyncio.create_subprocess_exec(
            soffice,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            workdir,
            str(source),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
            # soffice は子のプロセス（soffice.bin）を起こすので、まとめて止められるようグループを分ける
            start_new_session=True,
            # LibreOffice は設定をホームに書くので、作業用のディレクトリを使わせる
            env={**os.environ, "HOME": workdir},
        )
        try:
            await asyncio.wait_for(process.wait(), timeout_seconds)
        except TimeoutError as error:
            await _kill_group(process)
            raise PdfConversionError("PDF への変換に時間がかかりすぎました") from error
        except asyncio.CancelledError:
            # 実行が止められたときも、LibreOffice を残さない
            await _kill_group(process)
            raise
        output = Path(workdir) / "certificate.pdf"
        if process.returncode != 0 or not output.exists():
            raise PdfConversionError("PDF に変換できませんでした")
        return output.read_bytes()


async def _kill_group(process: asyncio.subprocess.Process) -> None:
    """LibreOffice とその子のプロセスをまとめて止め、終わるのを待つ。"""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    await process.wait()
