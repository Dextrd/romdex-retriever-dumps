"""The dumping tools retriever's HTTP API (Romdex retrieval contract v1.0)."""

from __future__ import annotations

from typing import Any

from pathlib import Path

from romdex_retriever import Candidate, FetchRequest, ListRequest, Retriever, Work, env, error

from .dumps import Dumps

VERSION = "0.1.0"
SETTLE_SECONDS = 120

SETTINGS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "keepOriginals": {
            "type": "boolean", "default": True, "title": "Keep originals",
            "description": "Copy each dump's image and logs, leaving the tool's output as it is. Off, they're moved.",
        },
        "removeLeftovers": {
            "type": "boolean", "default": False, "title": "Remove what a ripper leaves behind",
            "description": "With originals not kept, delete a disc's folder once its image is taken, intermediate files and all.",
        },
        "settleSeconds": {
            "type": "integer", "minimum": 0, "maximum": 86400, "default": SETTLE_SECONDS, "title": "Wait for the tool to finish",
            "description": "Seconds a dump has to be left unchanged before it's taken. Rippers can pause for a while between steps.",
        },
    },
}

retriever = Retriever({
    "id": "romdex.retrieval.dumps",
    "name": "Dumping tools",
    "version": VERSION,
    "contractVersion": "1.0",
    "description": "Takes finished dumps from the output folders of disc rippers and cartridge dumpers, with the tools' logs.",
    "homepage": "https://github.com/Dextrd/romdex-retriever-dumps",
    "settingsSchema": SETTINGS_SCHEMA,
    "access": {"network": [], "files": ["dumps (read, and write when moving files out)", "staging (write)"]},
})
app = retriever.app
dumps = Dumps(env("DUMPS_ROOT", "/dumps"))


def _settle(settings: dict[str, Any]) -> float:
    return float(settings.get("settleSeconds", SETTLE_SECONDS))


@retriever.on_health
def health(settings: dict[str, Any]) -> dict[str, Any]:
    if not dumps.root.is_dir():
        return {"status": "unhealthy", "message": f"The dumps folder {dumps.root} isn't mounted."}
    count = len(dumps.finished(_settle(settings)))
    return {"status": "healthy", "message": f"{count} finished dump{'' if count == 1 else 's'} waiting"}


@retriever.on_list
def list_dumps(request: ListRequest) -> list[Candidate]:
    if not dumps.root.is_dir():
        raise error(503, f"The dumps folder {dumps.root} isn't mounted.", "source-unavailable")
    return [dumps.candidate(d) for d in dumps.finished(_settle(request.settings))]


@retriever.on_fetch
def fetch(request: FetchRequest, directory: Path) -> Work:
    return lambda job: dumps.fetch(job, request.candidate.candidate_id, directory, request.settings)
