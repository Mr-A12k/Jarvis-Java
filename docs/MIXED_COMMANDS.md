# Tamil and mixed-language task commands

TaskPlanner accepts a small set of explicit Tamil and Tamil-English forms and maps them to the existing task actions. These are typed-command examples; speech recognition output can use phonetic spellings.

| Example | Planned action |
| --- | --- |
| `நோட்பேட் திற` | Open Notepad |
| `கணிப்பான் திறக்கவும்` | Open Calculator |
| `browser open pannu` / `notepad ah thira` | Open the named app |
| `இணையத்தில் தேடு Tamil poems` | Search the web for `Tamil poems` |
| `google la search pannu weather in Chennai?` | Search the web for `weather in Chennai?` |
| `search pannunga தமிழ் poems!` | Search the web for `தமிழ் poems!` |
| `குறிப்பு எழுது: Buy milk, then call Amma!` | Create a note with the text after the colon unchanged |

Normalization applies only to recognized command scaffolding and known app names. Search and note text stays opaque, including punctuation and instruction-like text. Explicit multi-step sequences retain the planner's existing limits and validation. Trading commands remain blocked; normalization does not add a new tool or bypass the task permission checks.
