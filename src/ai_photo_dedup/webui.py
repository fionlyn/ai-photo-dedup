"""Gradio Web UI for ai-photo-dedup."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from ai_photo_dedup.core import PhotoDedup


def launch_webui(port: int = 7860, share: bool = False):
    """Launch the Gradio web interface."""
    import gradio as gr

    def scan_photos(directory, engine, threshold, dry_run):
        """Scan handler for the web UI."""
        if not directory or not Path(directory).is_dir():
            return "❌ Please enter a valid directory path.", "", []

        dedup = PhotoDedup(engine=engine, threshold=threshold)
        result = dedup.scan(directory)

        if not result.groups:
            summary = (
                f"✨ No duplicates found!\n\n"
                f"Scanned: {result.total_scanned} photos\n"
                f"Time: {result.scan_time_seconds:.1f}s"
            )
            return summary, "", []

        # Summary
        summary = (
            f"📊 **Scan Complete**\n\n"
            f"- Photos scanned: **{result.total_scanned}**\n"
            f"- Duplicate groups: **{len(result.groups)}**\n"
            f"- Total duplicates: **{result.total_duplicates}**\n"
            f"- Wasted space: **{result.human_wasted}**\n"
            f"- Scan time: **{result.scan_time_seconds:.1f}s**\n"
            f"- Engine: **{result.engine}**"
        )

        # Groups detail
        groups_text = ""
        for i, group in enumerate(result.groups[:50]):
            groups_text += f"### Group {i+1} ({len(group.photos)} photos)\n"
            groups_text += f"✅ **Keep:** `{group.best.path.name}` ({group.best.human_size})\n"
            for dup in group.duplicates:
                groups_text += f"❌ Dup: `{dup.path.name}` ({dup.human_size}, {dup.similarity*100:.0f}% similar)\n"
            groups_text += "\n"

        # Gallery images (best from each group)
        gallery = []
        for group in result.groups[:20]:
            try:
                gallery.append(str(group.best.path))
            except Exception:
                pass

        if dry_run:
            removed = dedup.clean(result.groups, dry_run=True)
            summary += f"\n\n🔍 **Dry run:** would remove {len(removed)} files"

        return summary, groups_text, gallery

    def clean_photos(directory, engine, threshold):
        """Clean handler — actually move duplicates to trash."""
        if not directory or not Path(directory).is_dir():
            return "❌ Invalid directory."

        dedup = PhotoDedup(engine=engine, threshold=threshold)
        result = dedup.scan(directory)

        if not result.groups:
            return "✨ Nothing to clean."

        removed = dedup.clean(result.groups, dry_run=False)
        return f"🗑️ Moved {len(removed)} duplicates to trash. Freed ~{result.human_wasted}."

    # Build the UI
    with gr.Blocks(
        title="📸 AI Photo Dedup",
        theme=gr.themes.Soft(),
    ) as app:
        gr.Markdown("# 📸 AI Photo Dedup\n### Find and remove duplicate photos with AI")

        with gr.Row():
            with gr.Column(scale=2):
                dir_input = gr.Textbox(
                    label="📁 Photo Directory",
                    placeholder="/path/to/your/photos",
                    info="Enter the full path to your photo folder",
                )
                with gr.Row():
                    engine_input = gr.Dropdown(
                        choices=["hash", "clip", "hybrid"],
                        value="hash",
                        label="🧠 Engine",
                    )
                    threshold_input = gr.Slider(
                        minimum=0.5, maximum=1.0, value=0.95, step=0.01,
                        label="🎯 Threshold",
                    )
                with gr.Row():
                    scan_btn = gr.Button("🔍 Scan", variant="primary", size="lg")
                    clean_btn = gr.Button("🗑️ Clean Duplicates", variant="stop", size="lg")

            with gr.Column(scale=3):
                summary_output = gr.Markdown(label="Summary")
                clean_output = gr.Textbox(label="Clean Result", visible=True)

        groups_output = gr.Markdown(label="Duplicate Groups")
        gallery_output = gr.Gallery(label="Best Photos from Each Group", columns=4, height="auto")

        scan_btn.click(
            fn=scan_photos,
            inputs=[dir_input, engine_input, threshold_input, gr.State(True)],
            outputs=[summary_output, groups_output, gallery_output],
        )
        clean_btn.click(
            fn=clean_photos,
            inputs=[dir_input, engine_input, threshold_input],
            outputs=[clean_output],
        )

    app.launch(server_port=port, share=share)
