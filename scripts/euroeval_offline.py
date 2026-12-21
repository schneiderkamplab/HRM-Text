"""Resolve cached Hub snapshots when a new EuroEval run has no Arrow cache."""

from pathlib import Path


def offline_loader(load_dataset):
    def load(path, *args, **kwargs):
        try:
            return load_dataset(path, *args, **kwargs)
        except ConnectionError:
            if not isinstance(path, str) or path.count("/") != 1 or Path(path).exists():
                raise
            from huggingface_hub import snapshot_download

            snapshot = snapshot_download(
                path, repo_type="dataset", revision=kwargs.get("revision"), local_files_only=True
            )
            # Preserve the dataset card's config and split mapping.
            return load_dataset(snapshot, *args, **kwargs)

    return load
