# Development methodology and AI-assisted engineering

I would rather you hear this from me than guess it: an AI assistant, Claude, did most of the building.
This page separates what is mine, what is not, and what I still have to check.

## Who did what

| Part | Me | AI assistance | Tested by | Reviewed by me |
|---|---|---|---|---|
| Topic: connect IT infrastructure with measurement technology | chose it | an AI assistant suggested it | | yes, own choice |
| Technology stack, 0 € budget, simulated data | chose it | an AI assistant suggested it | | yes, own choice |
| Rule: no claim of real maintenance or calibration experience | set it | | | yes, own rule |
| Asked for measured results, engineering documentation and an open AI statement | asked for it | | | yes, own request |
| Architecture and [decisions 0002 to 0007](TECHNICAL_DECISIONS.md) | | Claude | drills | not yet |
| Python code, SQL and settings | | Claude | automatic tests, drills | not yet |
| Tests, drill, security check, backup script | | Claude | they run on GitHub | not yet |
| Experiments, detective game and [Footprints page](FOOTPRINTS.md) | asked for them | Claude built and wrote them | automatic tests | not yet |
| Fault drills and [incident reports](incident-reports/README.md) | | Claude ran and wrote them | stored data | not yet |
| Documents and diagrams | | Claude, first version | links are tested | not yet |
| [Own drills on an own computer](LEARNING_JOURNAL.md) | open | guide by Claude | | not yet |

"Not yet" is not modesty. It changes only when I have really read or run that part.

## What "tested" means here

Automatic tests show that the code does what Claude expected. They do not show that a person
understood it. That is why the two columns are separate.

The code also had real defects. The two most serious ones are a single message that could stop the
monitor ([incident 4](incident-reports/04-bad-message-crash.md)), and readings that disappeared although
ten drills had passed ([incident 5](incident-reports/05-the-lucky-test.md)).

## Notes in the code

The comments use simple comparisons, like a night guard or a stopped clock, because I want my projects
to talk to the reader in plain words. Claude drafted them in my voice, and the other texts here too.
