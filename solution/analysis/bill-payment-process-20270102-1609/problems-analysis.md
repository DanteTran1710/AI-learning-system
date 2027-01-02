# Problems analysis: bill payment process

R-01 comes from the user's request. R-02 to R-06 follow from the user's decisions D-01 to D-05 (context-research.md). R-07 to R-09 are the analyst's assumptions. How often each problem happens is still unknown.

## Requirements

### R-01: Analyze a bill payment process
**Requirement**: The user needs an analysis of a bill payment process.
**Stakeholder**: Requester
**Label**: Stated
**Quote**: "analyzes a bill payment process" (context-research.md, "Request, word for word")
**Context**: C-01, C-02, C-09

### R-02: Notice a wrong reference before paying
**Requirement**: Payers need to notice a wrong biller, reference, or amount before the money leaves their account.
**Stakeholder**: Payer
**Label**: Implied: the user set a rule for it (D-01)
**Quote**: "if not block to pay" (context-research.md, D-01)
**Context**: C-07

### R-03: Know the state and dates of a payment
**Requirement**: Payers need to know whether the biller has received and posted their payment, and on which date.
**Stakeholder**: Payer
**Label**: Implied: the user set a rule for it (D-03)
**Quote**: "should check on cus's payment date, not arrive date, but still mark pending." (context-research.md, D-03)
**Context**: C-01, C-06

### R-04: Post each payment to the right account
**Requirement**: The biller's payment clerks need every received payment to be recorded on the correct customer account.
**Stakeholder**: Biller's payment clerk
**Label**: Implied: the user set a rule for it (D-02)
**Quote**: "every account number only for one payer, can't recorded to another cus" (context-research.md, D-02)
**Context**: C-04, C-08

### R-05: Avoid paying the same bill twice
**Requirement**: Payers need protection against paying, or being debited for, the same bill more than once by mistake.
**Stakeholder**: Payer
**Label**: Implied: the user set a rule for it (D-04)
**Quote**: "both transaction will be under reviewd & proceed after 48 hours working (not include weekends)" (context-research.md, D-04)
**Context**: C-05

### R-06: Get a payment error corrected
**Requirement**: Payers need to report a payment error and learn the outcome.
**Stakeholder**: Payer
**Label**: Implied: the user set a rule for it (D-05)
**Quote**: "work with only bank, because payment was completed though banking app" (context-research.md, D-05)
**Context**: C-07, C-10

### R-07: Follow the rules of the country
**Requirement**: The process needs to follow the country's rules on payment authentication, error correction, and personal data.
**Stakeholder**: Compliance officer
**Label**: Assumed: the requester must name the country, then a legal expert must confirm the rules
**Context**: C-10, C-11
**Left out**: the country is unknown, so no rule can be chosen. C-10 (United States) and C-11 (European Union) are examples only.

### R-08: Pay supplier invoices
**Requirement**: A company's accounts payable staff need to approve and pay supplier invoices.
**Stakeholder**: Accounts payable clerk
**Label**: Assumed: the requester must say whether this is the process meant
**Context**: C-09
**Left out**: this is a different process with other steps and users. The analysis assumes consumer bills. If the user means supplier invoices, a new case is needed.

### R-09: Pay a bill late for lack of money
**Requirement**: Payers who cannot pay a bill in full by its due date need a way to deal with it.
**Stakeholder**: Payer
**Label**: Assumed: the requester must say whether late payment is in scope
**Context**: C-03
**Left out**: some late payment may come from lack of money, which a better payment process may not fix (C-03, United States).

## Process used for this analysis

Assumed: a consumer pays a household bill electronically. The steps are a general outline, based on C-01 (an old design) and C-08. They do not describe the user's real process.

| Step | Who | What happens | What can go wrong |
|---|---|---|---|
| 1. Issue | Biller | Sends a bill with amount, due date, and reference | Not studied |
| 2. Enter and check | Payer | Enters the biller, reference, and amount | Wrong reference (P-01) |
| 3. Pay | Payer, payer's bank or payment provider | Confirms the payment, and the account is debited | Same bill paid or debited twice (P-04) |
| 4. Transfer | Banks and payment network | Move the money and the payment data to the biller | The payer cannot tell where the payment is (P-03) |
| 5. Post | Biller's payment clerk | Records the payment on the customer's account | Not matched, or wrong account (P-02) |
| 6. Correct | Payer, biller, bank | Report and correct errors | Unclear who corrects it (P-05) |

## Stakeholders
All roles except the requester are assumed.

| Role | Goal | Main pain point |
|---|---|---|
| Requester | Understand the process | Unknown |
| Payer | Pay the right bill once, and know that it is settled | Errors are hard to see and to reverse |
| Biller's payment clerk | Record each payment on the right account | Payments without a usable reference |
| Payer's bank or payment provider | Carry out the payment as ordered | Unknown |
| Compliance officer | Follow the rules | The country is unknown |

## Problems

## P-01: Payers can send a payment with a wrong reference

**Unclear**: "analyzes a bill payment process" (the request names no problem; this one is assumed)
**Clear**: Assumed: payers who enter a wrong biller, reference, or amount do not notice it before they pay, so the money does not settle their bill and may be hard to get back.
**Expected**: Payers notice the mistake before the money leaves their account.
**Impact**: High (provisional): the bill stays unpaid although the payer paid. In one Australian scheme only the biller decides on a reversal (C-07). How often it happens here is unknown.
**Rule**: a payment by account number needs the company's name. Without it, the payment is blocked (D-01).
**Source**: R-01, R-02; C-07

### Possible causes
| Cause | Evidence | Confidence |
|---|---|---|
| The payer copies a long reference by hand | Assumption | low |
| The reference is not checked against the biller's customers before payment | Assumption; whether it is checked here is unknown. C-07 shows a scheme that does check references | low |
| The bill shows several numbers, and the payer picks the wrong one | Assumption | low |

**Next test**: sort a sample of payments with a wrong reference by type: typing mistakes point to the first cause, valid numbers of another kind to the third. If references in an impossible format were accepted, the second cause contributes.

### Solved when
A payer who enters a wrong reference learns about it before the payment is made.

### Open questions
- D-01 catches a missing company name. It does not catch a mistyped number that belongs to another customer of the same company. Should the app also show or check the customer's name? The user can answer.
- Is the reference checked today, and by whom? The bank can answer.

## P-02: Received payments are not recorded on the right account

**Unclear**: "analyzes a bill payment process" (the request names no problem; this one is assumed)
**Clear**: Assumed: the biller's payment clerks receive payments that match no customer account or are recorded on the wrong one, so customers who paid still appear to owe money.
**Expected**: Each received payment is recorded on the correct customer account.
**Impact**: High (provisional): in United States auto loans, consumers got late fees and extra interest after wrong posting (C-04). How often it happens here is unknown.
**Rule**: one account number belongs to one customer, and a payment is never recorded for another customer (D-02).
**Source**: R-01, R-04; C-04, C-08

### Possible causes
| Cause | Evidence | Confidence |
|---|---|---|
| No match: the payment arrives with a missing or impossible reference | C-08 describes payments that cannot be linked to an account; the reason is an assumption | medium |
| Wrong account: the payer's wrong reference belongs to another customer | Assumption; would link this problem to P-01. C-04 does not give the cause | low |
| Errors stay open: the biller does not look for posting errors itself | C-04: servicers mostly learned of them from complaints | medium |
| Payment data is lost or changed between the banks and the biller | Assumption | low |

**Next test**: compare the reference the payer entered with the one the biller received, for a sample of unmatched and wrongly posted payments. If both are wrong, the first or second cause fits. If they differ, the fourth fits. If both are right, the error happened at the biller. For the third cause, count how many wrong postings were found by the biller and how many by customers.

### Solved when
Every received payment is either on the correct account or visible as waiting for a decision.

### Open questions
- How many payments are unmatched or posted wrongly, and how long do they wait? The biller's finance team can answer.
- How does the biller find wrong postings before a customer complains? US-06 covers only known ones. The biller's finance team can answer.

## P-03: Payers cannot tell whether a bill is settled

**Unclear**: "analyzes a bill payment process" (the request names no problem; this one is assumed)
**Clear**: Assumed: after paying, payers cannot tell whether and when the biller received and recorded the payment, so they cannot be sure that the bill was settled by its due date.
**Expected**: Payers know the current state of a payment and the dates that count.
**Impact**: Medium (provisional): the payment may still arrive correctly, but the payer is left unsure. No source on this problem was found (context-research.md, "Not found").
**Rule**: the payment date decides whether the bill is on time, not the arrival date. Until it is posted, the payment shows as pending (D-03).
**Source**: R-01, R-03; C-01, C-06

### Possible causes
| Cause | Evidence | Confidence |
|---|---|---|
| Paying and posting happen at different parties and times | C-01 describes separate steps at the banks and the biller (old design) | medium |
| The payer sees one date, but several dates matter | C-06: with paper checks, the debit could come before the chosen date (United States) | low |
| The biller does not report back when a payment is posted | Assumption | low |

**Next test**: follow five payments from debit to posting, and note what the payer can see at each step. A gap only after the biller received the money points to the third cause.

### Solved when
A payer can say whether a payment was posted, and on which date, without contacting anyone.

### Open questions
Does the biller accept the payment date as on time? D-03 works only if it does. The biller can answer.

## P-04: The same bill is paid twice by mistake

**Unclear**: "analyzes a bill payment process" (the request names no problem; this one is assumed)
**Clear**: Assumed: payers pay, or are debited for, the same bill more than once by mistake, so they are short of that money until it is returned.
**Expected**: A bill is paid twice only when the payer decides to do so.
**Impact**: Medium (provisional): the money can usually be claimed back (assumption), but the payer lacks it meanwhile. One incident in the United States caused repeated debits in one day (C-05); it does not show a normal rate.
**Rule**: both payments go under review and proceed after 48 hours, without Saturdays and Sundays (D-04).
**Source**: R-01, R-05; C-05

### Possible causes
| Cause | Evidence | Confidence |
|---|---|---|
| The payer is unsure that the first payment worked, and pays again | Assumption; would link this problem to P-03 | low |
| The payer pays by hand while an automatic payment is also set up | Assumption | low |
| A processing mistake sends the same debit again | C-05: one incident at a payment processor | low |

**Next test**: for a sample of duplicates, compare how each payment was started. Two manual payments point to the first cause, manual plus automatic to the second, and one order with two debits to the third.

### Solved when
No bill is paid a second time without the payer's decision.

### Open questions
- D-04 lets both payments proceed, so a mistaken second payment still goes through unless someone stops it. May the payer cancel one during the 48 hours? US-03 proposes yes. The user can answer.
- What happens if the first payment was already posted and can no longer be held? The bank can answer.
- Do public holidays count? The user can answer.
- How many duplicate payments are returned each month? The bank can answer.

## P-05: Payers do not know who will correct a payment error

**Unclear**: "analyzes a bill payment process" (the request names no problem; this one is assumed)
**Clear**: Assumed: payers who find a payment error do not know whether the biller or the bank must correct it, or by when, so the error stays open longer.
**Expected**: Payers report an error once, and learn who handles it and how it ends.
**Impact**: Medium (provisional): an error stays open longer, and the payer may be treated as late meanwhile. How often it happens here is unknown.
**Rule**: the payer deals only with the bank, because the payment was made in the banking app (D-05).
**Source**: R-01, R-06; C-07, C-10

### Possible causes
| Cause | Evidence | Confidence |
|---|---|---|
| Several parties are involved, and the payer cannot see which one decides | C-07: in one Australian scheme, the biller decides on reversal although the payer paid through a bank | medium |
| No time limit for an answer is agreed or told to the payer | Assumption; C-10 shows that the United States sets limits for some payments | low |

**Next test**: follow ten closed complaints. Several handovers between parties point to the first cause, and long waits at one party to the second.

### Solved when
A payer who reports an error can name who handles it and when an answer is due.

### Open questions
- Can the bank return money that the biller already received, without the biller's agreement? In one Australian scheme the biller decides (C-07). The bank can answer.
- Within what time must the bank answer? The bank can answer, and a legal expert once the country is known.

## Conflicts
- Who corrects a wrong reference in Australia: one provider sends the payer to the biller, and unopened sources gave mixed advice (context-research.md, "Conflicts"). For this process, the payer deals only with the bank (D-05).

## Open questions
| Question | Who can answer | Affects |
|---|---|---|
| Are these consumer bills? The decisions speak of a customer with a banking app, which fits, but it was not said directly | Requester | Everything |
| Is there an existing process, and what are its real steps? Or is it a new one? | Requester | The process table and all problems |
| What is going wrong today, and what should the analysis help decide? | Requester | Impact and priority of all problems |
| Which country and bill types? (Channel: banking app, D-05) | Requester | R-07, all stories |
| How many payments are unmatched, posted wrongly, duplicated, or disputed? | Biller's finance and support teams | Impact of P-01 to P-05 |
| Should the customer's name also be checked, to catch a mistyped number? | Requester | P-01, US-01 |
| May the payer cancel one of two payments during the 48 hours? | Requester | P-04, US-03 |
| Can the bank return a payment without the biller's agreement, and by when? | Bank | P-05, US-05 |
| Which rules apply? | Legal expert, once the country is known | R-07, US-05 |

## Check against the request
| The request says | Result | Covered by |
|---|---|---|
| "analyzes a bill payment process" | partly: a general process is analyzed, because the user's own process is unknown | R-01; P-01 to P-05 |
| D-01 | yes | R-02; P-01; US-01 |
| D-02 | yes | R-04; P-02; US-04, US-06 |
| D-03 | yes | R-03; P-03; US-02 |
| D-04 | yes, with a proposed right to cancel | R-05; P-04; US-03 |
| D-05 | yes | R-06; P-05; US-05 |
