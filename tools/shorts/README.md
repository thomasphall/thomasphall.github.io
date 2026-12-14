# Blog Shorts

[Open Blog Shorts in Actions](https://github.com/thomasphall/thomasphall.github.io/actions/workflows/blog-shorts.yml).

After **Build and Deploy** succeeds on main, the workflow compares that commit with the previous successful build. Each newly added Markdown file in `_posts/` gets its own video job. Existing posts stay untouched. A renamed file counts as new. The workflow skips future dates, hidden posts, posts marked `published: false`, and posts marked `short: false`.

For an older article, a scheduled article whose date has passed, a previously unpublished file, or a revised script, select **Run workflow** on main and enter the filename without the date or extension, such as `openshift-vm-unresponsive-alert`. Open the completed run and download **short-…** under Artifacts. The bundle contains a vertical 1080 × 1920 MP4 with synthetic narration and burned-in captions, an SRT with approximate timings, a cover, the script and a description with the article URL. Artifacts are available to signed-in GitHub users for 30 days on this public repository. Keep private material out of the inputs.

## Editorial control

The generator uses the social title or article title. It prefers three consecutive sentences from the introduction and otherwise selects excerpts in article order. Review the clips for context and technical pronunciation before sharing. No social accounts, paid services or API keys are required. There is no automatic social publishing.

For precise narration, add `tools/shorts/scripts/<slug>.json` before publishing. Each scene is an array of four strings containing a label, headline, narration and layout. Use `intro`, `quote` and `end` for general topics. The extra diagrams in the VMware example contain specific cutover numbers. Keep narration around 90 words. Rendering fails for insufficient prose, excessive length, text that cannot fit or invalid streams.

## Local preview

From the repository root with Python 3.12, curl, FFmpeg and ffprobe installed, run these commands in a virtual environment.

```sh
python -m pip install -r tools/shorts/requirements.txt
python -m unittest discover -s tools/shorts
python tools/shorts/render.py openshift-vm-unresponsive-alert
```

Files appear under `tools/shorts/out/<slug>/`. Piper runs locally using the [LJ Speech medium voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/medium). The renderer checks both model downloads against SHA-256 hashes. It reuses the site's Inter font.
