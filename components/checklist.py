from __future__ import annotations

from typing import Any, Dict, List
import streamlit as st


def render_checklist(visit_id: str, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Render up to 5 touch-friendly checklist items and return updated responses."""
    total = len(items)
    done = sum(1 for i in items if i.get("answer"))
    pct = int((done / total) * 100) if total else 0

    st.progress(pct / 100.0, text=f"Checklist Completion: {done}/{total} ({pct}%)")

    updated: List[Dict[str, Any]] = []
    for item in items:
        order = item["display_order"]
        req_label = " *" if item.get("is_required") else ""
        checked = st.checkbox(
            f"{order}. {item['question']}{req_label}",
            value=bool(item.get("answer")),
            key=f"chk_{visit_id}_{order}",
        )
        note = st.text_input(
            f"Note for Q{order} (optional)",
            value=item.get("notes") or "",
            key=f"note_{visit_id}_{order}",
            placeholder="Brief observation...",
        )
        updated.append(
            {
                "display_order": order,
                "question": item["question"],
                "answer": checked,
                "notes": note,
                "is_required": item.get("is_required", 1),
            }
        )
    return updated
