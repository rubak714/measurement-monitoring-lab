# Ideas borrowed from accredited laboratories

ISO/IEC 17025:2017 describes what a competent testing or calibration laboratory has to do.
This project **is not accredited, not audited and does not claim to follow the standard**. I
used some of its topics as a study list and asked: what would this look like in a small system?

| Topic in the standard | What this lab does about it | What is missing for real life |
|---|---|---|
| 6.4 Equipment | register with serial number, location, range, history and an out of service state | real instruments, real checks before use |
| 6.5 Metrological traceability | calibration dates with a due date, all invented | certificates and an unbroken chain |
| 7.5 Technical records | every reading has two timestamps, bad values stay visible, the equipment log records who and when | protection against changes, retention rules |
| 7.6 Measurement uncertainty | a small calculation with type A and type B | a complete budget for each method |
| 7.7 Validity of results | comparison of two thermometers | control charts, comparisons with other laboratories |
| 7.10 Nonconforming work | only readings with the flag `good` may be used | a decision about results that were already reported |
| 7.11 Control of data | separate accounts, Grafana can only read | validated software, backups, access reviews |
| 8.7 Corrective actions | an incident needs a written cause and action before it is closed | a check later on whether the action really helped |

The standard itself is a paid document. This table uses only its public table of contents and
my own short descriptions.
