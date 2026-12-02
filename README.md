# Chronicle

![Chronicle on sample data: export the year's chats, summarize each, roll them up, then ask Claude about the year](docs/demo.webp)

A searchable archive of your Claude conversations, built on your own machine. Every conversation gets a short summary, and those roll up into half-month, quarter and year entries, so you can look back at what you decided six months ago. An MCP server lets Claude read those summaries, or the exact passage when the wording matters.

![Chrome](https://img.shields.io/badge/Chrome-555555?logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA0OCA0OCI%2BPHBhdGggZmlsbD0iI0VBNDMzNSIgZD0iTTI0IDJhMjIgMjIgMCAwIDEgMTkuMDUgMTFIMjRhMTEgMTEgMCAwIDAtMTAuMiA2LjlMNS42IDEyQTIyIDIyIDAgMCAxIDI0IDJ6Ii8%2BPHBhdGggZmlsbD0iIzM0QTg1MyIgZD0iTTQuOTUgMTMgMTQuNDcgMjkuNUExMSAxMSAwIDAgMCAyNiAzNC44TDIxIDQ1LjhBMjIgMjIgMCAwIDEgNC45NSAxM3oiLz48cGF0aCBmaWxsPSIjRkJCQzA0IiBkPSJNNDMuMDUgMTNBMjIgMjIgMCAwIDEgMjEuNSA0NS45TDMzLjUgMjkuNUExMSAxMSAwIDAgMCAzMCAxM3oiLz48Y2lyY2xlIGN4PSIyNCIgY3k9IjI0IiByPSIxMC41IiBmaWxsPSIjZmZmIi8%2BPGNpcmNsZSBjeD0iMjQiIGN5PSIyNCIgcj0iOC40IiBmaWxsPSIjNDI4NUY0Ii8%2BPC9zdmc%2B)
![Firefox 127+](https://img.shields.io/badge/Firefox_127%2B-555555?logo=firefoxbrowser&logoColor=FF7139)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=FFD43B)
[![License](https://img.shields.io/github/license/andres-al-campos/Chronicle?color=2a8f3a)](LICENSE)

## Why Chronicle

Claude can already [search your past chats](https://support.claude.com/en/articles/11817273), on paid plans, when you ask it to. It finds pieces of conversations, and chats inside a project are searched only from that project. Chronicle is for looking back over a long time:

- **It sees everything at once.** Conversations in and out of projects are in one record.
- **It steps back.** Chronicle writes entries for half-months, quarters and years, so you can ask what a season was about.
- **It's yours.** The record is plain text files on your computer, and stays there if a chat is deleted.

## Features

### Export

- **All or part.** Fetch every conversation, or those updated between two dates. It keeps going with the popup closed.
- **Only what changed.** Conversations that haven't changed since you last downloaded them are skipped. Deleted ones are noted.
- **Pick what to save.** Conversations are listed with title, date and word count, and the ones you check are saved as one JSON file.
- **Badge.** Checked every hour. The toolbar icon counts what changed since your last export, or shows a red "!" when you're signed out.
- **Weekly reminder.** One notification a week, only when something changed or you're signed out.

### Summaries

- **One command.** `uv run chronicle` reads the newest export, summarizes each conversation that's new or changed, and updates the search index.
- **Preview.** `--dry-run` lists what would be summarized. `--ingest-only` reads the export and stops there. Neither calls Claude.
- **Period entries.** `uv run chronicle syn` writes the half-month, quarter and year entries that are missing or out of date. A month with fewer than 10 conversations gets one entry instead of two.
- **Your pick of model**, effort, and how many run at once.
- **Nothing lost.** A conversation deleted on claude.ai is moved to a `deleted` folder, with its summary.

### Search

- **From the terminal.** Searches titles, topics and keywords, and the summaries' text if you ask. It can be narrowed to a period or to the conversations marked most significant.
- **From Claude.** An MCP server lets Claude find conversations, list them by date or project, read summaries and entries, see which themes keep coming back, and quote the exact words of a conversation.

### Cost and safety

- **Costs are yours to choose.** Reading exports and searching are free and can run on their own. Summaries use your Claude account, so they run only when you start them.
- **On your computer.** The text of a conversation goes to Claude when it's summarized, or when you let Claude read the record. Nothing else leaves.
- **Conversations aren't trusted.** Anything you once pasted into a chat could hold instructions, so Claude summarizes with its file-writing and shell tools turned off.

## Compatibility

- **Browsers:** Chrome, or Firefox 127 or later.
- **Computer:** Python 3.11 or later with [uv](https://docs.astral.sh/uv/), [Node](https://nodejs.org) 20 or later to build the extension, and [Claude Code](https://claude.com/claude-code), signed in, for summaries. I've only used it on a Mac.
- **claude.ai:** a change to claude.ai can break the export until Chronicle is updated.

## Getting Started

The newest code isn't in a release yet, so build it.

**1. Build the extension.**

```bash
git clone https://github.com/andres-al-campos/Chronicle.git
cd Chronicle
./build.sh
```

**2. Load it.**

- **Chrome:** open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and pick `artifacts/chrome/`.
- **Firefox:** open `about:debugging` → **This Firefox** → **Load Temporary Add-on** and pick the zip in `artifacts/`. Firefox removes it when it quits.

**3. Set up the summaries.**

```bash
uv venv
uv pip install -e ./pipeline
claude auth login
```

**4. Export and summarize.** Click Chronicle in the toolbar, export, and move the file into `pipeline-data/inbox/`. Then:

```bash
uv run chronicle --dry-run   # shows what would be summarized
uv run chronicle             # does it
```

## Optional Setup

- **Ask Claude:** run `uv pip install -e './pipeline[mcp]'`, then add this to Claude Desktop's `claude_desktop_config.json` and restart Claude Desktop.

  ```json
  {
    "mcpServers": {
      "chronicle": { "command": "/absolute/path/to/Chronicle/.venv/bin/chronicle-mcp" }
    }
  }
  ```

- **Read exports as they arrive (Mac only):** run `uv run chronicle install-agent`. It calls no model, so it's free.

## Command Line

```bash
uv run chronicle                    # read the newest export, summarize, update search
uv run chronicle --dry-run          # show what would be summarized
uv run chronicle --ingest-only      # only read the export
uv run chronicle status             # what's in, what's out of date
uv run chronicle summarize -d 2026_Q2   # one date or period; --force does it again
uv run chronicle syn                # period entries that are missing or out of date
uv run chronicle syn -p 2026_Q2     # one period
uv run chronicle find "word"        # search; --body includes the summaries' text
uv run chronicle ls                 # conversations in a table
uv run chronicle stale              # what needs summarizing
uv run chronicle rebuild-state      # rebuild its records from the files
uv run chronicle install-agent      # read exports as they arrive (Mac only)
```

`uv run chronicle --help` lists the rest.

## Project Structure

```
Chronicle/
├── extension/       # the browser extension
├── pipeline/
│   └── chronicle/   # the command line and the MCP server
├── files/           # the prompts, and the first designs
├── tests/           # checks, and drives that run the extension
├── dev/features/    # what each feature does
└── build.sh         # build and check the extension
```

## License

[AGPL-3.0](LICENSE). How the parts fit together is in [development](docs/development.md).
