# Blog Shorts

[Open Blog Shorts in Actions](https://github.com/thomasphall/thomasphall.github.io/actions/workflows/blog-shorts.yml).

After **Build and Deploy** succeeds on main, the workflow compares that commit with the previous successful build. Each newly added Markdown file in `_posts/` gets its own video job. Existing posts stay untouched. A renamed file counts as new. The workflow skips future dates, hidden posts, posts marked `published: false`, and posts marked `short: false`.

For an older article, a scheduled article whose date has passed, a previously unpublished file, or a revised script, select **Run workflow** on main and enter the filename without the date or extension, such as `openshift-vm-unresponsive-alert`. Open the completed run and download **short-…** under Artifacts. The bundle contains a vertical 1080 × 1920 MP4 with synthetic narration and burned-in captions, an SRT with approximate timings, a cover, the script and a description with the article URL. Artifacts are available to signed-in GitHub users for 30 days on this public repository. Keep private material out of the inputs.

## Editorial control

The generator uses the social title or article title. It prefers three consecutive sentences from the introduction and otherwise selects excerpts in article order. Review the clips for context and technical pronunciation before sharing. Rendering runs offline once dependencies are installed. YouTube publishing is optional and requires the channel connection below.

For precise narration, add `tools/shorts/scripts/<slug>.json` before publishing. Each scene is an array of four strings containing a label, headline, narration and layout. Use `intro`, `quote` and `end` for general topics. The extra diagrams in the VMware example contain specific cutover numbers. Keep narration around 90 words. Rendering fails for insufficient prose, excessive length, text that cannot fit or invalid streams.

## Local preview

From the repository root with Python 3.12, curl, FFmpeg and ffprobe installed, run these commands in a virtual environment.

```sh
python -m pip install -r tools/shorts/requirements.txt
python -m unittest discover -s tools/shorts
python tools/shorts/render.py openshift-vm-unresponsive-alert
```

Files appear under `tools/shorts/out/<slug>/`. Piper runs locally using the [LJ Speech medium voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/medium). The renderer checks both model downloads against SHA-256 hashes. It reuses the site's Inter font.

## YouTube connection

Use a Google Cloud project with YouTube Data API v3 enabled. Configure Google Auth Platform for offline access with youtube.upload and youtube.readonly scopes. External apps in Testing require frequent reauthorization. Use a Desktop OAuth client, keep its JSON outside this repository, and sign in to GitHub CLI with access to manage this repository's Actions secrets.

On macOS, save the Desktop client JSON in Downloads with its original filename. Keep it private. The script uses Python 3 and GitHub CLI, creates a temporary virtual environment, and opens Google consent. Select @thomasphall. On success it stores three encrypted GitHub secrets, enables automatic public uploads by setting YT_CHANNEL_ID and immediately dispatches both the VMware cutover and OpenShift alert videos.

Run from any directory in Terminal.

```sh
curl -fsSL https://raw.githubusercontent.com/thomasphall/thomasphall.github.io/main/tools/shorts/setup-mac.sh -o "$HOME/Downloads/setup-shorts.sh" &&
bash "$HOME/Downloads/setup-shorts.sh"
```

If the script asks for a file, drag the Desktop client JSON from Finder into Terminal and press Return. To retry after installing a missing dependency, run `bash "$HOME/Downloads/setup-shorts.sh"`.

New posts now request public visibility on YouTube automatically. These technical videos are classified as general audience. Manual renders only publish when the checkbox is selected. Keep the full article line in the YouTube description so retries can recognize existing uploads. If YouTube restricts visibility or an upload fails, check Studio and the workflow run. A failed render in a batch prevents the publishing job for that batch. Run individual slugs manually to recover.

Remove the repository variable YT_CHANNEL_ID to pause publishing. To disconnect, also remove the three YT_ secrets and revoke the app in Google Account permissions.
