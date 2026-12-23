# Local assistant commands

Voice and typed chat share the task transport. Dictation leaves text editable until submission. The planner accepts instructions only from the submitted command. It never interprets search results or file excerpts as commands.

| Example | Behavior |
| --- | --- |
| Open a browser and search for local AI tools | Launch DuckDuckGo and independently search for sources. Continue research even if launching fails. |
| Search for Tamil literature | Summarize search excerpts and display HTTPS sources with retrieval time. |
| Refresh that | Repeat the preceding completed search or market request. |
| Read https://example.org | Read the page using Playwright and summarize it. |
| Open notepad then focus notepad | Launch an allowlisted application and request focus. |
| Desktop status | Show platform and session capabilities. |
| Write note: Call Sam tomorrow | Create a unique UTF-8 file in Documents/Jarvis Notes and open it in an editor. |
| Search my files for payment schedule | Retrieve indexed excerpts with file paths. |
| /code explain this function | Generate text without executing it. |
| Research today's market status | Retrieve Nifty, Sensex and S&P 500 quotes with timestamps. Quotes can be delayed. |
| /stock MSFT | Retrieve a ticker. No broker connection or order placement. |
| Draft an email about the project | Generate editable text and open [Gmail review](GMAIL.md). |
| இணையத்தில் தேடு தமிழ் இலக்கியம் | Search the web for Tamil literature. |
| கணிப்பான் திறக்கவும் | Launch the allowlisted calculator. |
| குறிப்பு எழுது: Call Amma | Create an editable local note. |
| டெஸ்க்டாப் நிலை | Show desktop capabilities. |

Tamil and code-switched command forms are normalized only for the small set of listed tool intents. Search and note text remains user data. The local calculator handles explicit numeric expressions in English, Tamil and mixed forms (for example, `what is 7 plus 5?`, `கணக்கு: ௨௫ பெருக்கல் ௪`, and `கணக்கிடு 9 minus 4`) using decimal arithmetic. It does not execute scripts or infer an arithmetic expression from general questions.

## Execution and extension

In automatic search mode, exact requests for a documentation home such as `Python docs` or `official documentation for PostgreSQL` use a fixed HTTPS catalog. It covers Git, Maven, Node.js, PostgreSQL, Python, React and TypeScript. The client reads the publisher page, strips navigation and scripts, and returns the page title, URL and excerpt. It never interpolates the query into a destination URL. If a publisher is unavailable the ordinary search provider may still fail or return a human-verification challenge.

For email, a model availability check runs before generation. If unavailable, JARVIS opens an empty manual draft. The form still requires review and explicit approval. Connection failures never authorize sending.

POST {"text":"desktop status"} to /api/v1/tasks/stream with the same auth headers as chat. Each newline-delimited JSON record includes status, message, steps, sources and checkedAt. /run aggregates results. Stop cancels pending steps. Previously started applications and saved notes remain.

Join up to four commands with “then” for at most six actions. All parts are checked first. Notes and mail stay intact. A failed tool stops the sequence except for the independent browser search fallback. Unmatched conversational requests continue to the existing chat pipeline.

Add a rule to TaskPlanner and a handler to TaskController, then test invalid inputs, cancellation and side effects. Keep platform code in DesktopTools. The task registry has no shell, deletion or overwrite handler. Legacy desktop, MCP and coding endpoints have separate permissions.

## Platform limits

Windows uses Notepad and Calculator. Linux tries gedit, Kate, Mousepad or Xed and GNOME Calculator or KCalc. Launch checks for immediate process failure. Window visibility is unverified. Focus uses the Windows desktop service or wmctrl on X11. Direct focus is unavailable on Wayland. See [speech](LOCAL_SPEECH.md) and [local checks](LOCAL_CHECKS.md).
