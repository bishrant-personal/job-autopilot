# Browser control

**Company sites go through the helper window** (`company-sites.md`). This file is for LinkedIn, other job boards, and any site that refuses the helper window.

The person chooses the browser in setup (`Browser` in Preferences). Use their real, signed-in browser when possible: job sites remember their logins and saved details there.

## chrome (default): Claude in Chrome extension

Tools: `mcp__claude-in-chrome__*`. If they are deferred, load them in one ToolSearch call:

```
select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find,mcp__claude-in-chrome__form_input,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__file_upload,mcp__claude-in-chrome__browser_batch
```

- Start with `tabs_context_mcp`, then create **one** new tab with `tabs_create_mcp` and reuse it for the whole run. Never take over the person's own tabs.
- Text over pixels: `get_page_text` for listings and job descriptions, the extraction script (`fields.md`) through `javascript_tool` for forms, `form_input` to fill, `file_upload` for resume and letter files, `computer` screenshots only to confirm a submit or when something does not respond.
- Group several actions into one `browser_batch` call where the tool allows.
- Never click anything that opens a browser alert or confirm dialog; it freezes the extension.
- Not connected: tell the person to install or enable the Claude in Chrome extension and sign in, then retry once.

## desktop: the Claude desktop app's built-in browser

Tools: `mcp__Claude_Browser__*` (only inside the Claude desktop app). Same rules: one tab, text first. The person signs in to job sites inside that browser once; it remembers them.

## edge, firefox (or any other): Playwright MCP

Add the server once (user scope), with a persistent profile so logins survive:

```bash
claude mcp add --scope user playwright -- npx @playwright/mcp@latest --browser msedge --user-data-dir "<data folder>/browser-profile"
# Firefox: --browser firefox      Chrome without the extension: --browser chrome
```

Check current flags with `npx @playwright/mcp@latest --help` before adding; they change between versions. Then restart Claude Code. Tools are `mcp__playwright__browser_*` (`browser_navigate`, `browser_snapshot`, `browser_evaluate`, `browser_type`, `browser_fill_form`, `browser_file_upload`, `browser_click`). First run: open the main job boards and let the person sign in in that window.

## Pace and safety (every browser)

- One application at a time, one tab, a few seconds between submits.
- A sign-in page: if the browser has already filled the saved password, press Sign in. Otherwise the person signs in. Captcha, "verify you are human": stop, tell the person, wait for them to finish, then continue that same job. If they are away, mark `Blocked` and move on.
- Before the final submit in `review` mode: show company, role, the letter's first line and every extra answer, and wait for "go".
- After submit: confirm with page text ("Thank you", "Application submitted", a confirmation number) before marking `Applied`. No confirmation after one re-read → `Unconfirmed` with an Issue `submit-unconfirmed` (Owner You), never `Applied`, and never click submit a second time.
