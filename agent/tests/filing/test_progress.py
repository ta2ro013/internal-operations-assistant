from ag_ui.core import ActivitySnapshotEvent, BaseEvent

from agent.filing.progress import STEP_LABELS, CertificateProgress


def make_progress() -> tuple[CertificateProgress, list[BaseEvent]]:
    events: list[BaseEvent] = []
    return CertificateProgress(events.append), events


def snapshot(event: BaseEvent) -> ActivitySnapshotEvent:
    assert isinstance(event, ActivitySnapshotEvent)
    return event


def statuses(event: BaseEvent) -> list[str]:
    return [step["status"] for step in snapshot(event).content["steps"]]


def test_start_marks_step_running_and_later_steps_pending() -> None:
    """2つ目の手順を始めたとき、1つ目が済み、2つ目が実行中、残りが待ちになった進捗を流すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    progress, events = make_progress()
    progress.start(0, "横浜市の様式を探しています")
    progress.done(0, "見つかりました")

    # ---------------------
    # Act
    # ---------------------
    progress.start(1, "ダウンロードしています")

    # ---------------------
    # Assert
    # ---------------------
    assert statuses(events[-1]) == ["done", "running"] + ["pending"] * (
        len(STEP_LABELS) - 2
    )
    assert (
        snapshot(events[-1]).content["steps"][1]["detail"] == "ダウンロードしています"
    )


def test_every_snapshot_uses_same_message_id() -> None:
    """何度進捗を流しても、同じ messageId と activityType で流すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    progress, events = make_progress()

    # ---------------------
    # Act
    # ---------------------
    progress.start(0, None)
    progress.done(0, None)
    progress.finish("/api/certificates/receipt-1")

    # ---------------------
    # Assert
    # ---------------------
    snapshots = [snapshot(event) for event in events]
    assert {event.message_id for event in snapshots} == {snapshots[0].message_id}
    assert {event.activity_type for event in snapshots} == {"certificate_progress"}


def test_fail_marks_step_failed_with_error() -> None:
    """手順が失敗したとき、その手順を失敗にし、理由を error に入れて流すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    progress, events = make_progress()
    progress.start(0, None)

    # ---------------------
    # Act
    # ---------------------
    progress.fail(0, "様式が見つかりませんでした")

    # ---------------------
    # Assert
    # ---------------------
    assert statuses(events[-1])[0] == "failed"
    assert snapshot(events[-1]).content["error"] == "様式が見つかりませんでした"


def test_finish_marks_all_steps_done_with_pdf_url() -> None:
    """作成が終わったとき、すべての手順を済みにし、PDF の URL を入れて流すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    progress, events = make_progress()

    # ---------------------
    # Act
    # ---------------------
    progress.finish("/api/certificates/receipt-1")

    # ---------------------
    # Assert
    # ---------------------
    assert statuses(events[-1]) == ["done"] * len(STEP_LABELS)
    assert snapshot(events[-1]).content["pdfUrl"] == "/api/certificates/receipt-1"
