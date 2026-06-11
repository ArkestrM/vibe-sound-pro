"""
Helper utilities
"""

import os
import logging
from typing import Optional
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()


def setup_logging(log_file: str = "logs/vibe_sound.log", level: str = "INFO"):
    """Настраивает логирование"""
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger('vibe_sound')


def print_banner():
    """Выводит баннер приложения"""
    banner = """
 _    ___      __    ____                  __  ___     __             __  
| |  / (_)____/ /___/ / /_____  ___  ____/  |/  /__  / /_____  ____/ /__
| | / / / ___/ / __  / / ___/ / / / / __  /|_/ / _ \/ __/ __ \/ __  / -_)
| |/ / / /__/ / /_/ / / (__  ) /_/ / / /_/ /  / /  __/ /_/ /_/ / /_/ / __/ 
|___/_/\___/_/\__,_/_/\___/\__, /  \____/_/  /_/\___/\__/\____/\__,_/\___/ 
                         /____/                                              
    """
    console.print(Panel(
        Text(banner, style="cyan"),
        title="[bold magenta]Vibe Sound Production[/bold magenta]",
        subtitle="[dim]AI-ассистент для звукорежиссёров[/dim]",
        border_style="cyan"
    ))


def print_success(message: str):
    """Выводит сообщение об успехе"""
    console.print(f"[bold green]✓[/bold green] {message}")


def print_error(message: str):
    """Выводит сообщение об ошибке"""
    console.print(f"[bold red]✗[/bold red] {message}")


def print_info(message: str):
    """Выводит информационное сообщение"""
    console.print(f"[cyan]ℹ[/cyan] {message}")


def print_warning(message: str):
    """Выводит предупреждение"""
    console.print(f"[bold yellow]⚠[/bold yellow] {message}")


def confirm_action(prompt: str) -> bool:
    """Запрашивает подтверждение действия"""
    response = console.input(f"[yellow]{prompt}[/yellow] (y/n): ").lower()
    return response in ['y', 'yes', 'да']


def format_list(items: list, title: Optional[str] = None) -> str:
    """Форматирует список для вывода"""
    result = []
    if title:
        result.append(f"[bold]{title}:[/bold]")
    for i, item in enumerate(items, 1):
        result.append(f"  {i}. {item}")
    return "\n".join(result)


def safe_input(prompt: str, default: Optional[str] = None) -> str:
    """Безопасный ввод с значением по умолчанию"""
    try:
        value = console.input(prompt).strip()
        return value if value else (default or "")
    except (KeyboardInterrupt, EOFError):
        return default or ""


def ensure_dir(path: str):
    """Создает директорию если не существует"""
    os.makedirs(path, exist_ok=True)


def truncate_text(text: str, max_length: int = 100) -> str:
    """Обрезает текст до указанной длины"""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."
