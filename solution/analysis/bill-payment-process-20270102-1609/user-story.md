# User stories: bill payment process

All stories are drafts: they changed after the last review. Rules marked D-01 to D-05 are the user's decisions (context-research.md). The rest is proposed.

## US-01: Check a bill before paying it

> **US-01: Check a bill before paying it** (Must: a wrong payment leaves the bill unpaid)
>
> As a payer, I want to be warned about wrong bill details before I pay, so that my money settles the right bill.
>
> **Acceptance criteria**
> 1. Given a reference that the biller recognizes, when I enter it with an amount, then I see the biller's name, the reference, and the amount I entered before I confirm.
> 2. Given a reference that the biller does not recognize, when I enter it, then I am told so and cannot confirm the payment.
> 3. Given an empty reference, or an entered amount of 0, when I try to continue, then I am told which detail to correct and no payment is made.
> 4. Given a bill that the biller has confirmed as mine, with 80.00 due, when I enter 800.00, then I see both amounts and must confirm the difference before I can pay.
> 5. Given a recognized reference that the biller has not confirmed as mine, when I enter it, then I see a warning that the bill may belong to someone else, no amount due is shown, and I must confirm again before I can pay.
> 6. Given that the reference cannot be checked at the moment, when I try to pay, then I am told that it is unchecked and no payment is made unless I confirm again.
> 7. Given that I entered an account number without the company's name, when I try to pay, then the payment is blocked and I am told to add the company's name.
> 8. Given a company's name that does not match the account number, when I try to pay, then the payment is blocked and I am told that they do not match.
>
> **Rules**: a payment by account number always needs the company's name (D-01). The amount due is shown only for a bill that the biller has confirmed as the payer's own. For any other bill, the customer's name, address, and balance are never shown.
> **Dependencies**: the biller can confirm whether a reference exists, whether it belongs to the payer, and what amount is due.
> **Assumptions**: blocking a name that does not match (criterion 8) is proposed; D-01 speaks only of a missing name. If ownership can rarely be confirmed, payers see the warning in criterion 5 often and may ignore it. The amounts are examples. How a biller confirms that a bill is the payer's own is open. Allowing payment after a second confirmation in criteria 5 and 6 is proposed and needs the Product Owner's decision.
> **Source**: P-01; R-02, D-01, C-07

## US-02: Follow a payment until it is posted

> **US-02: Follow a payment until it is posted** (Should: payers are left unsure, but the payment may still arrive)
>
> As a payer, I want to see how far my payment has come, so that I know whether the bill was settled by its due date.
>
> **Acceptance criteria**
> 1. Given a payment I have confirmed, when I look it up, then I see its current state: pending, posted, or failed.
> 2. Given a posted payment, when I look it up, then I see the dates it was debited, received by the biller, and posted.
> 3. Given a failed payment, when I look it up, then I see that the bill is still unpaid and what I can do next.
> 4. Given a payment not posted within 3 working days after I confirmed it, when I look it up, then I see that it is still pending, that it is delayed, and that I can contact my bank.
> 5. Given a payment made by another customer, when I try to look it up, then I see no details of it.
> 6. Given a bill due on Friday that I pay on Friday, when the payment arrives on Monday, then the bill counts as paid on time.
> 7. Given a payment that is not posted yet, when I look it up, then I see "pending" and the date I paid.
>
> **Rules**: the payment date decides whether a bill is on time, not the arrival date (D-03).
> **Dependencies**: the biller reports when a payment is received and posted.
> **Assumptions**: the limit of 3 working days is proposed. The biller must accept the payment date as on time. A failed payment does not count as paid.
> **Source**: P-03; R-03, D-03, C-01, C-06

## US-03: Avoid paying the same bill twice

> **US-03: Avoid paying the same bill twice** (Should: the payer lacks the money until it is returned)
>
> As a payer, I want to be warned when I am about to pay a bill again, so that I do not lose the use of that money by mistake.
>
> **Acceptance criteria**
> 1. Given a bill I have already paid in full, including a payment that is still pending, when I start a new payment for it, then I see the date and amount of the first payment before I can confirm.
> 2. Given that warning, when I cancel, then no second payment is made.
> 3. Given that warning, when I confirm the new payment anyway, then both payments show as under review, with the date and time when they will proceed.
> 4. Given an automatic payment planned for the same bill, when I start to pay by hand, then I see the planned date and amount before I can confirm.
> 5. Given one payment that I have confirmed and whose result is not shown yet, when I confirm that same payment again, then my account is debited once.
> 6. Given a bill of 80.00 of which I have paid 30.00, when I pay the remaining 50.00, then I get no warning about a duplicate and no review starts.
> 7. Given two payments under review since Friday 10:00, when 48 hours have passed without Saturday and Sunday, then both proceed on Tuesday at 10:00.
> 8. Given two payments under review, when I cancel one before the 48 hours end, then only the other one proceeds.
>
> **Rules**: two payments for the same bill are both reviewed and proceed after 48 hours, without Saturdays and Sundays (D-04). Confirming the same payment again never causes a second debit; only starting a new payment can. The warning covers only payments made through the same service. Payments made elsewhere are not known to it.
> **Assumptions**: cancelling during the review (criterion 8) is proposed; without it, both payments go through. "48 hours" is read as 48 clock hours on weekdays, not 48 office hours. Public holidays, and a first payment that was already posted, are open. The amounts are examples.
> **Source**: P-04; R-05, D-04, C-05

## US-04: Resolve an unmatched payment

> **US-04: Resolve an unmatched payment** (Must, provisional: customers who paid may be charged late fees)
>
> As a biller's payment clerk, I want to find payments that match no customer account and assign them, so that customers who paid are not treated as owing money.
>
> **Acceptance criteria**
> 1. Given a received payment whose reference matches no account, when I open the unmatched payments, then I see its amount, date received, and the reference as it arrived.
> 2. Given an unmatched payment, when I assign it to a customer account, then it appears on that account with the original date received and is no longer listed as unmatched.
> 3. Given an account that does not exist, when I try to assign a payment to it, then I am told so and the payment stays unmatched.
> 4. Given an unmatched payment whose owner I cannot identify, when I mark it for return, then it is listed as waiting for return with my reason.
> 5. Given a payment that has been unmatched for more than 5 working days since it was received, when I open the list, then it is marked as overdue.
> 6. Given an employee without permission to assign payments, when they try to assign one, then they are refused and the payment stays unmatched.
> 7. Given a payment whose account number belongs to one customer, when I try to assign it to another customer, then I am refused and the payment stays unmatched.
>
> **Rules**: one account number belongs to one customer (D-02). Each assignment records who made it, when, and why.
> **Assumptions**: the limit of 5 working days is proposed. The original payment date is kept too, because it decides whether the bill is on time (D-03).
> **Source**: P-02; R-04, D-02, C-04, C-08

## US-05: Report a payment error

> **US-05: Report a payment error** (Should: payers can still contact the bank directly)
>
> As a payer, I want to report a payment error once and have only my bank handle it, so that I am not sent back and forth between the biller and my bank.
>
> **Acceptance criteria**
> 1. Given one of my payments, when I report it as wrong account, wrong amount, or paid twice, then I receive a case number from my bank and the date an answer is due.
> 2. Given an open report, when I look it up, then I see that it is being checked and the date an answer is due.
> 3. Given an accepted report, when I look it up, then I see what will be corrected and by which date.
> 4. Given a refused report, when I look it up, then I see the reason and what I can do next.
> 5. Given an open report whose answer date has passed, when I look it up, then I see that it is overdue and how to contact my bank.
> 6. Given a payment that already has an open report, when I report it again, then I see the existing case number and no second case is opened.
> 7. Given a report without a chosen payment or type of error, when I send it, then I am told what is missing and no case is opened.
>
> **Rules**: the payer deals only with the bank, never with the biller (D-05). A payer can report and see only their own payments.
> **Dependencies**: the biller answers the bank when money must be returned or moved.
> **Assumptions**: an answer is due within 10 working days: this is proposed, and the law of the country may set another limit.
> **Source**: P-05; R-06, D-05, C-07, C-10

## US-06: Move a wrongly posted payment

> **US-06: Move a wrongly posted payment** (Must: wrong posting has led to late fees and extra interest elsewhere)
>
> As a biller's payment clerk, I want to move a payment from the wrong customer account to the right one, so that the customer who paid does not bear the cost of our mistake.
>
> **Acceptance criteria**
> 1. Given a payment on the wrong account, when I move it to the right one, then it appears only on the right account, with its original date received.
> 2. Given late fees charged because of the wrong posting, when I move the payment, then I see those fees and can cancel them.
> 3. Given that moving the payment leaves the first account with an unpaid bill, when I am about to confirm, then I see the amount that becomes due there.
> 4. Given a target account that does not exist, when I try to move the payment, then I am told so and the payment stays where it was.
> 5. Given an employee without permission to move payments, when they try, then they are refused and both accounts stay unchanged.
> 6. Given a payment whose account number belongs to one customer, when I try to move it to another customer, then I am refused and the payment stays where it was.
>
> **Rules**: a payment belongs only to the customer with its account number (D-02). Each move records who made it, when, and why.
> **Assumptions**: D-02 should prevent wrong postings; this story covers those that still happen. That the clerk may cancel late fees needs confirmation by the biller. The wrong posting is already known, for example from a payer's report; finding it earlier is an open question in P-02.
> **Source**: P-02; R-04, D-02, C-04

## Review

The version before these changes passed review in round 2 of 2. This version has not been reviewed. The 4 suggestions from that review were handled: pending first payments (US-03), ignored warnings (US-01), the unsupported "cannot be stopped" claim (C-07, P-01, US-01), and the missing test (P-02).
