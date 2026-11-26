import asyncio
import os
from pathlib import Path

import pytest

from agent.filing.pdf import PdfConversionError, convert_to_pdf


def fake_soffice(tmp_path: Path, script: str) -> str:
    """LibreOffice の代わりに動く小さなスクリプトを置き、そのパスを返す。"""
    path = tmp_path / "fake-soffice"
    path.write_text("#!/bin/sh\n" + script)
    path.chmod(0o755)
    return str(path)


@pytest.mark.anyio
async def test_convert_to_pdf_returns_converted_file(tmp_path: Path) -> None:
    """LibreOffice が PDF を書き出したとき、その PDF の中身を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    # 引数は --headless --convert-to pdf --outdir <出力先> <Excel>
    soffice = fake_soffice(
        tmp_path,
        'name=$(basename "$6" .xlsx)\nprintf "%%PDF-1.7 fake" > "$5/$name.pdf"\n',
    )

    # ---------------------
    # Act
    # ---------------------
    pdf = await convert_to_pdf(b"PK\x03\x04", soffice=soffice)

    # ---------------------
    # Assert
    # ---------------------
    assert pdf == b"%PDF-1.7 fake"


@pytest.mark.anyio
async def test_convert_to_pdf_raises_when_soffice_fails(tmp_path: Path) -> None:
    """LibreOffice が失敗したとき、PdfConversionError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    soffice = fake_soffice(tmp_path, "exit 1\n")

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(PdfConversionError):
        await convert_to_pdf(b"PK\x03\x04", soffice=soffice)


@pytest.mark.anyio
async def test_convert_to_pdf_raises_when_no_pdf_written(tmp_path: Path) -> None:
    """LibreOffice が成功を返したのに PDF を書き出さなかったとき、PdfConversionError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    soffice = fake_soffice(tmp_path, "exit 0\n")

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(PdfConversionError):
        await convert_to_pdf(b"PK\x03\x04", soffice=soffice)


@pytest.mark.anyio
async def test_convert_to_pdf_kills_soffice_and_its_children_on_timeout(
    tmp_path: Path,
) -> None:
    """LibreOffice が時間内に終わらないとき、PdfConversionError にし、LibreOffice が起こした子のプロセスも止めること"""
    # ---------------------
    # Arrange
    # ---------------------
    child_pid_file = tmp_path / "child.pid"
    # 本物の soffice のように子のプロセス（soffice.bin）を起こして、終わらない
    soffice = fake_soffice(tmp_path, f"sleep 30 &\necho $! > {child_pid_file}\nwait\n")

    # ---------------------
    # Act
    # ---------------------
    with pytest.raises(PdfConversionError):
        await convert_to_pdf(b"PK\x03\x04", soffice=soffice, timeout_seconds=0.5)

    # ---------------------
    # Assert
    # ---------------------
    child_pid = int(child_pid_file.read_text())
    await asyncio.sleep(0.1)
    with pytest.raises(ProcessLookupError):
        os.kill(child_pid, 0)
