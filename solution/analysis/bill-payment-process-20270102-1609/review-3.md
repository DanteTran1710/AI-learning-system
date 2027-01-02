# Review 3: Bill payment process

**Verdict**: FAIL
**Must fix**: 6
**Should fix**: 13
**Round**: 3 (requested by the user)
**Checked**: 4 files: 9 requirements, 5 problems, 6 stories, 11 findings (plus 5 user decisions and the log)

## Must fix
| # | File | Location | What is wrong | Right when |
|---|---|---|---|---|
| 1 | user-story.md, US-01; context-research.md, D-01 and Terms | US-01 criterion 1: "Given a reference that the biller recognizes, when I enter it with an amount, then I see the biller's name"; criterion 7: "Given that I entered an account number without the company's name, when I try to pay, then the payment is blocked" | "Reference" and "account number" are never linked. Terms defines only "Customer reference number". If they are the same number, criterion 1 shows the company's name to a payer who entered none, while criterion 7 blocks that payer. If they differ, a payment by reference avoids D-01. In a banking app, "account number" in D-01 could also mean the company's bank account. This second reading is not mentioned, although US-01, US-04 and US-06 depend on the choice. A tester cannot tell which criterion applies. | Terms says what "account number" means in D-01 and D-02 and how it relates to "reference". The chosen reading is labeled as assumed, with a question to the user. US-01 criteria 1 to 6 say whether the company's name was entered, and no longer clash with criterion 7. |
| 2 | problems-analysis.md, P-02; user-story.md, US-06 | P-02 cause 2: "the payer's wrong reference belongs to another customer"; US-06 criterion 6: "Given a payment whose account number belongs to one customer, when I try to move it to another customer, then I am refused"; US-06 Assumptions: "D-02 should prevent wrong postings" | This conflict is hidden. If a payer mistypes a number that belongs to another customer, D-02 as read here places the payment on that customer's account. US-06 criterion 6 then refuses to move it to the customer who paid. US-06 can therefore correct only the biller's own mistakes. The case in P-02 cause 2, which P-01 also names as not caught by D-01, has no correction path in US-06. D-02 does not prevent it, and no open question or log entry says so. | P-02 and US-06 state the conflict between D-02 and a mistyped but valid number. US-06 says it covers only payments posted against their own account number. The user is asked how the other case is corrected (moved as an exception, or returned through the bank). The log lists the question. |
| 3 | user-story.md, US-02 and US-06 | US-02 criterion 2: "I see the dates it was debited, received by the biller, and posted"; US-06 criterion 1: "with its original date received" | D-03 makes the payment date decisive, not the arrival date. A posted payment in US-02 does not show the payment date, so the payer cannot check the stated benefit ("whether the bill was settled by its due date"). C-06 shows that the debit date can differ from the payer's chosen date. US-06 keeps only the arrival date when a payment is moved, so the right customer could still be treated as late. | US-02 criterion 2 also shows the payment date, and US-06 criterion 1 keeps it. Both say that this date decides whether the bill is on time. |
| 4 | user-story.md, US-02 and US-03 | US-02 criterion 1: "I see its current state: pending, posted, or failed"; US-03 criterion 3: "both payments show as under review"; US-03 criterion 8: "when I cancel one" | The stories contradict each other. US-02 gives a closed list of three states. US-03 adds "under review" and creates cancelled payments. The same lookup cannot pass both stories. It is also unclear whether the 48-hour hold counts towards the "3 working days" in US-02 criterion 4. | One list of states is used in both stories. It says how "under review" relates to the "pending" of D-03, what a cancelled payment shows, and whether the hold counts towards the delay limit. |
| 5 | problems-analysis.md, P-04 and "Check against the request"; user-story.md, US-03 | P-04 Rule: "both payments go under review and proceed after 48 hours"; check table: "D-04: yes, with a proposed right to cancel" | D-04 requires a review, but the files treat it only as a waiting time with a label. Nobody is named as the reviewer, and nothing says what is checked or whether the review can stop a payment. This gap is not in the open questions, the US-03 assumptions, or the log, yet D-04 is marked "yes". The Product Owner would think the decision is fully covered. | The open questions ask who reviews, what is checked, and whether the review can change the outcome. Any assumed answer is labeled. The check table says "partly" until this is answered, and the log lists it. |
| 6 | problems-analysis.md, R-02 and R-06 | R-02: "Payers need to notice a wrong biller, reference, or amount", labeled "Implied: the user set a rule for it (D-01)"; R-06: "report a payment error and learn the outcome", labeled "Implied: the user set a rule for it (D-05)" | The labels cover more than the user said. D-01 speaks only of a missing company name. It does not imply a check of the amount or of a wrong reference. D-05 says only who the payer works with, not that the payer learns the outcome. The introduction repeats the claim: "R-02 to R-06 follow from the user's decisions". The Product Owner would take the analyst's additions as the user's own needs. | The labels separate the two parts: what follows from D-01 or D-05 is Implied, and the rest is Assumed with the person who must confirm it. The introduction agrees. |

## Should fix
| # | File | Location | Suggestion |
|---|---|---|---|
| 1 | context-research.md, request sources and limits | "It is the only source"; "country, product, bill type, channel, and period are all unknown"; "Not in `context-research.md`" | Update these after the decisions. D-05 names the banking app, and problems-analysis.md already says "Channel: banking app, D-05". The last text points to its own file. |
| 2 | context-research.md, D-02 | "every account number only for one payer" read as "belongs to one customer" | Say that "payer" is read as the account's customer. Under another reading, only that person may pay, which would conflict with US-01 criterion 5. Ask the user. |
| 3 | context-research.md, D-04; problems-analysis.md, P-04; log.md | "48 hours working" | Only US-03 says that this is read as 48 clock hours on weekdays, not 48 office hours. The difference is several days. Put the reading in D-04 and the question in P-04 and the log. |
| 4 | context-research.md, C-07 | "The first point about cancellation is also stated by Zeller" | No such first point is left, and the claim is marked "do not rely on it". Remove or reword it. |
| 5 | context-research.md, C-04 and C-07 | Quotes | The quotes do not show the late fees and complaints (C-04), or the reference check (C-07), that P-01, P-02 and US-06 use. Add quotes for these points. |
| 6 | problems-analysis.md, process table | Steps 2, 3 and 6 | Add D-01 to D-05 where they apply. Step 6 still lists "Payer, biller, bank" without saying that the payer deals only with the bank. |
| 7 | user-story.md, US-01 | "the customer's name, address, and balance are never shown" | P-01 asks whether the app should "show or check the customer's name". Link the rule to that open question, or limit the question to checking without showing. |
| 8 | user-story.md, US-02 | Criterion 6: "the bill counts as paid on time" | Say where this can be seen, for example what the payer sees on lookup. Criterion 7 partly repeats criterion 1. |
| 9 | user-story.md, US-03 | Criterion 3: "both payments show as under review" | Limit it to a first payment that is not yet posted. The posted case is listed as open, but the criterion still requires a result for it. |
| 10 | user-story.md, US-03 | Criterion 4 and P-04 causes 2 and 3 | Say whether the D-04 review also starts after criterion 4, when an automatic payment follows a manual one, and when a processing mistake causes the duplicate. Only criterion 3 starts it now. |
| 11 | user-story.md, US-04 | Criterion 7: "a payment whose account number belongs to one customer" | Criterion 1 defines unmatched as "matches no account", so this situation seems impossible. Give an example of when it occurs, or remove it. |
| 12 | user-story.md, US-04 | Criterion 2 and Assumptions: "The original payment date is kept too" | Move the payment date into criterion 2 so that it is tested. |
| 13 | user-story.md, US-05 | Criterion 1: "wrong account, wrong amount, or paid twice" | Add a type for a payment that is not posted. US-02 criterion 4 sends payers with a delayed payment to the bank, but no type fits. |

## Result by item
| Item | Result | Reason |
|---|---|---|
| Research and decisions (C-01 to C-11, D-01 to D-05) | FAIL | Must fix 1. The five decisions are quoted consistently, and D-03 and D-05 are read reasonably. |
| P-01 | PASS | No must fix in the problem itself. Its source R-02 has must fix 6. |
| P-02 | FAIL | Must fix 2 |
| P-03 | PASS | No must fix |
| P-04 | FAIL | Must fix 5 |
| P-05 | PASS | No must fix in the problem itself. Its source R-06 has must fix 6. |
| US-01 | FAIL | Must fix 1 |
| US-02 | FAIL | Must fix 3 and 4 |
| US-03 | FAIL | Must fix 4 and 5 |
| US-04 | PASS | Should fix 11 and 12 only |
| US-05 | PASS | Should fix 13 only |
| US-06 | FAIL | Must fix 2 and 3 |

The requirements have no row of their own in the requested list. R-02 and R-06 fail (must fix 6). R-01, R-03 to R-05 and R-07 to R-09 have no must fix.

## Not checked
- **Web sources**: no page was opened again. The quotes in C-01 to C-11 were checked only for consistency within the files and for how they are used.
- **The user's original messages**: the request and D-01 to D-05 were checked as copied in context-research.md, not against the conversation.
- **Earlier reviews**: review-1.md and review-2.md are not in the folder. The statements about them in log.md and user-story.md could not be confirmed.
- **The user's real process, country and laws**: these are unknown, so fit to the country and legal correctness could not be judged.
- **Approval**: this review approves nothing. Only the Product Owner can approve.
