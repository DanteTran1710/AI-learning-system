# Log: Bill payment process

- **Status**: draft. Review 3 failed with 6 must fix
- **Status values**: draft (new, or changed since the last review) → reviewed (passed review, not changed since) → approved (by the Product Owner)
- **Reviews**: 3. Rounds 1 (FAIL) and 2 (PASS) were on the earlier version. Round 3 (FAIL, 6 must fix, 13 should fix) is on this version: `review-3.md`
- **Updated**: 2027-01-02 16:46, by hand. The hook does not update this log

| File | Item | Description | Status | Updated |
|---|---|---|---|---|
| context-research.md | C-01 to C-11, D-01 to D-05 | Research and user decisions | draft | 2027-01-02 16:37 |
| problems-analysis.md | P-01 | Payers can send a payment with a wrong reference | reviewed | 2027-01-02 16:46 |
| problems-analysis.md | P-02 | Received payments are not recorded on the right account | draft | 2027-01-02 16:37 |
| problems-analysis.md | P-03 | Payers cannot tell whether a bill is settled | reviewed | 2027-01-02 16:46 |
| problems-analysis.md | P-04 | The same bill is paid twice by mistake | draft | 2027-01-02 16:37 |
| problems-analysis.md | P-05 | Payers do not know who will correct a payment error | reviewed | 2027-01-02 16:46 |
| user-story.md | US-01 | Check a bill before paying it | draft | 2027-01-02 16:37 |
| user-story.md | US-02 | Follow a payment until it is posted | draft | 2027-01-02 16:37 |
| user-story.md | US-03 | Avoid paying the same bill twice | draft | 2027-01-02 16:37 |
| user-story.md | US-04 | Resolve an unmatched payment | reviewed | 2027-01-02 16:46 |
| user-story.md | US-05 | Report a payment error | reviewed | 2027-01-02 16:46 |
| user-story.md | US-06 | Move a wrongly posted payment | draft | 2027-01-02 16:37 |

## Uncompleted problems

Each problem now has a rule from the user. These points are still open:

| Problem | Rule from the user | Still open |
|---|---|---|
| P-01 | Block the payment without the company's name (D-01) | A mistyped number can belong to another customer of the same company. Check the customer's name too? |
| P-02 | One account number belongs to one customer (D-02) | How often does it happen, and how are wrong postings found? |
| P-03 | The payment date counts; show pending until posted (D-03) | Does the biller accept the payment date as on time? |
| P-04 | Both payments are reviewed and proceed after 48 hours, without weekends (D-04) | May the payer cancel one? Do public holidays count? What if the first is already posted? |
| P-05 | Only the bank handles errors (D-05) | Can the bank return money without the biller's agreement, and by when? |

For the whole case: the country and bill types, the legal rules, a new review, and the Product Owner's approval.