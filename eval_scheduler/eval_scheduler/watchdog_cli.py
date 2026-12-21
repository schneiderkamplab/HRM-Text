"""Watchdog commands are opt-in and never imply recovery authorization."""
from pathlib import Path
import json
import typer

watchdog_app = typer.Typer(help='Local unattended scheduler health and incident journals.')


@watchdog_app.command('run')
def run(config: Path = typer.Option(...), once: bool = False):
    from .watchdog import run as execute
    execute(config, once=once)


@watchdog_app.command('supervise')
def supervise(config: Path = typer.Option(...)):
    from .watchdog import supervise as execute
    execute(config)


@watchdog_app.command('status')
def status(config: Path = typer.Option(...)):
    from .watchdog import configuration
    cfg = configuration(config)
    data = json.loads((Path(cfg['state_dir'])/'health.json').read_text())
    typer.echo(json.dumps(data, indent=2))
