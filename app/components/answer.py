"""Answer-related source card rendering."""
from html import escape


def source_card(source: dict, selected: bool = False, delay: float = 0) -> str:
    """Render a source as an escaped HTML card."""
    status = "Cited in the answer" if source.get("cited") else "Retrieved, not cited"
    selected_class = " selected" if selected else ""
    label = escape(str(source.get("label", "")))
    section = escape(str(source.get("section", "")))
    url = escape(str(source.get("url", "")), quote=True)
    delay_ms = max(0, round(delay * 1000))
    return (
        f'<article class="source-card{selected_class}" style="animation-delay:{delay_ms}ms">'
        f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>'
        f'<p>{section}</p><small>{status}</small></article>'
    )
