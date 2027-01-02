# Context research: bill payment process

## Request, word for word

"analyzes a bill payment process"

## Request sources

- The request above, typed by the user on 2027-01-02. It is the only source.
- No meeting notes, documents, company, country, bill type, or payment channel were supplied.

## User decisions, word for word

Given by the user on 2027-01-02, after the first analysis. They are rules for the process, not proof of how often a problem happens.

| ID | Decision | How it is read here |
|---|---|---|
| D-01 | "whenever payer type account number, should also have company's name => if not block to pay" | Without the company's name, a payment by account number is blocked |
| D-02 | "every account number only for one payer, can't recorded to another cus" | One account number belongs to one customer. A payment with that number is never recorded for another customer |
| D-03 | "should check on cus's payment date, not arrive date, but still mark pending." | The day the customer pays decides whether the bill is on time. The payment shows as pending until it is posted |
| D-04 | "both transaction will be under reviewd & proceed after 48 hours working (not include weekends)" | Both payments are held for review, and both proceed after 48 hours. Saturdays and Sundays do not count |
| D-05 | "work with only bank, because payment was completed though banking app" | The payer pays in a banking app, and reports errors only to the bank |

## Summary

1. A bill payment passes through several separate parties: biller, payer, payer's bank, network, biller's bank. "Paid" for the payer is not the same moment as "posted" at the biller (C-01, C-02).
2. Posting errors hurt payers even when they paid on time. In the United States, servicers often learned of them only from complaints (C-04).
3. The customer or account reference is a main control point for the biller. A wrong one leaves a payment unmatched, and in one Australian scheme only the biller decides on a reversal (C-07, C-08).
4. Consumer bill payment and accounts payable are different processes. Accounts payable adds a purchase order, invoice approval, and payments that cover several invoices (C-09). The user must choose.
5. Rules depend on the country. Examples were found for the United States and the European Union only (C-10, C-11).

**Limits**: country, product, bill type, channel, and period are all unknown. Findings are examples from the United States, Australia, India, and the European Union, not facts about the user's process. Research date: 2027-01-02.

**How quotes were taken**: pages were read through a fetch tool that returns extracts. Check a quote against the page before using it in a formal document.

## Findings

| ID | Question | Finding | Source and date | Quote | Confidence | Effect on the work |
|---|---|---|---|---|---|---|
| C-01 | 1. Steps and parties | **United States (older design).** The biller sends a bill with its reference number. The consumer orders payment at their bank. That bank sends a payment message into a network, which settles between the banks. The biller's bank releases the funds and passes a receivables file, which the biller uses to credit the customer. | [Patent US5920847A](https://patents.google.com/patent/US5920847A/en), 1990s; read in part | "A/R data file 40 passed from Bank B to biller B in an agreed-upon format" | Low to medium: old, and a patent describes a design, not current practice | Question: which of these parties and steps exist in the user's process? |
| C-02 | 1. Steps and parties | **India.** In the Bharat Bill Payment System, one unit onboards billers, another serves customers, and a central unit guarantees settlement and sets up complaint management. One organization's role therefore covers only part of the process. | [Legal 500 article on the Reserve Bank of India directions](https://www.legal500.com/intelligence/india/finance-and-banking/rbi%27s-master-direction-on-bharat-bill-payment-system), 2024-09-23; directions effective 2024-04-01 | "Biller operating unit ("BOU"), which onboards billers directly or through biller aggregators on the BBPS platform." | Medium: secondary source; the official page did not show the text | Question: whose view is analyzed (biller, bank, provider, or network)? |
| C-03 | 2. Payer problems: late | **United States.** 16% of adults did not pay all bills in full in the month before the 2025 survey. Of the adults who *struggled with bills*, 42% paid at least one late. The 42% is not a share of all adults. | [Federal Reserve, Economic Well-Being of U.S. Households in 2025](https://www.federalreserve.gov/publications/2026-economic-well-being-of-us-households-in-2025-economic-hardships.htm), May 2026 | "Over two-in-five people who struggled with bills (42 percent) paid one or more bills late." | High | Risk: some late payment comes from lack of money, which a better process may not fix |
| C-04 | 2. Payer problems: wrong posting | **United States, auto loans.** Servicers posted payments to the wrong account or as principal only. Consumers got late fees and extra interest. Servicers mostly learned of it from complaints. No count is given. | [CFPB Supervisory Highlights 24](https://www.govinfo.gov/content/pkg/FR-2021-07-08/html/2021-14525.htm), 2021-07-08; exams in 2020 | "posting payments to the wrong account or by posting certain payments as principal-only payments" | High for the finding; frequency unknown | Risk: posting errors may go unseen without a check on the biller's side |
| C-05 | 2. Payer problems: repeated or unauthorized debits | **United States, mortgages.** On 2021-04-23 a payment processor sent real customer data into the live network during a test. About $2.3 billion in unauthorized debits followed, affecting nearly 500,000 homeowners, some debited several times in one day. This was one incident, not a normal rate. | [CFPB press release on ACI Worldwide](https://www.consumerfinance.gov/archive/newsroom/cfpb-takes-action-aci-worldwide-illegally-processing-2-3-billion-mortgage-payments-homeowners-did-not-authorize/), 2023 | "initiating multiple transfers from the same accounts on the same day" | High | Risk: duplicate control and use of real data in tests, including at suppliers |
| C-06 | 2. Payer problems: timing | **United States, bank bill pay.** When the payee accepts only a paper check, the money can leave the account before the date the payer chose. Some consumers then paid overdraft fees. | [CFPB Supervisory Highlights 18](https://www.govinfo.gov/content/pkg/FR-2019-03-18/html/2019-04987.htm), 2019-03-18 | "the debit may occur earlier than the selected date" | High; old, and may matter less where checks are rare | Question: which dates does the payer see (chosen, debited, received, posted)? |
| C-07 | 2 and 3. Wrong reference, no recall | **Australia, BPAY.** Customer reference numbers are checked when the payment is made. The biller decides on any reversal. That a completed payment cannot be stopped was also noted, but the quote does not show it, so do not rely on it. Returned money may take up to 21 days. This describes one bank's service. | [CommBank, BPAY for business](https://www.commbank.com.au/business/payments/take-online-payments/bpay-for-business.html), undated. The first point about cancellation is also stated by [Zeller](https://www.myzeller.com/au/support/payment-using-the-wrong-bpay-details), undated | "The decision to reverse a payment is entirely a decision of the biller." | Medium: providers' own pages, undated | Question: is the reference checked before payment, and who can correct a mistake? |
| C-08 | 3. Biller problems: unmatched payments | **No country stated (software for public bodies).** A payment that cannot be linked to a current account is resolved, moved to another account, or held in a suspense account. No rate was found. | [Infor documentation](https://docs.infor.com/pub/11.1.x/en-us/useradminlib/pubblngug/sst1451953470873.html), undated | "You can also create a suspense account to hold unmatched payments until they can be transferred or resolved." | Low to medium: one vendor | Question: how many payments are unmatched today, and how long do they wait? |
| C-09 | 3 and 4. Accounts payable differs | **United States, business to business.** The buyer issues a purchase order, receives an invoice, and approves it before paying. The supplier then matches the payment to invoice records. Payment details can arrive separately, and one notice can cover several invoices. | [Cleveland Fed research brief](https://www.clevelandfed.org/publications/payments-research-brief/2026/prb-20260925-b2b-payments-part-two), 2026-09-25; also published by the [Kansas City Fed](https://www.kansascityfed.org/research/payments-system-research-briefings/b2b-payments-business-processing-and-challenges-to-achieving-straight-through-processing/) (same text, so not a second source) | "After approving an invoice, the buyer initiates payment from its AP function." | High | Limit: the user must choose one process; steps, users, and controls differ |
| C-10 | 5. Error resolution | **United States, Regulation E.** For consumer electronic transfers, notice is due within 60 days of the statement. The institution decides within 10 business days, or within 45 days if it gives provisional credit. Exceptions exist and were not studied. | [12 CFR 1005.11, Cornell Law School copy](https://www.law.cornell.edu/cfr/text/12/1005.11), read 2027-01-02 | "shall determine whether an error occurred within 10 business days of receiving a notice of error" | High for the text; a legal expert must confirm that it applies | Rule, if the process is in the United States |
| C-11 | 5. Payment authentication | **European Union, PSD2 Article 97.** Providers must apply strong customer authentication when a payer goes online to their account or starts an electronic payment. Remote payments must be tied to the amount and payee. Exemptions and any newer law were not checked. | [European Banking Authority, Article 97](https://eba.europa.eu/regulation-and-policy/single-rulebook/interactive-single-rulebook/16226), Directive 2015/2366, read 2027-01-02 | "dynamically link the transaction to a specific amount and a specific payee" | Medium: official text, but current status not checked | Rule, if the process is in the European Union |

## Terms

- **Biller**: the organization that issues the bill and receives the money (C-01).
- **Posting**: recording the payment on the customer's account at the biller (C-04).
- **Customer reference number**: the number that links a payment to a customer or bill (C-07).
- **Suspense account**: a holding account for payments that are not yet matched (C-08).
- **Accounts payable**: the function in a company that pays supplier invoices (C-09).
- **Reconciliation**: comparing sets of records, finding the differences, and correcting them (C-09).

## Conflicts

- **Who handles a wrong customer reference number in Australia.** Zeller sends the payer to the biller (page linked in C-07; no quote was saved). Search summaries of other Australian pages gave mixed advice, some pointing to the bank. Those pages were not opened, so this is a lead only. The payer's bank or the scheme can decide.

## Conclusions

These are the researcher's own reasoning, not sourced facts.

- The request fits at least two processes, consumer bill payment and accounts payable. The choice changes the users, steps, and rules (C-01, C-09).
- Payer and biller problems meet at the same points: the reference, the posting date, and the handling of exceptions (C-04, C-06, C-07, C-08).
- None of the figures measures the user's own process. They show what can go wrong, not how often it does there (C-03, C-05).

## Not found

- **The user's country, bill type, channel, period, and role.** Not in `context-research.md`. Assumed for this research: a consumer paying a household bill electronically. The user knows.
- **General rates of duplicate, misdirected, failed, or unmatched bill payments.** Not found in the searches made. The organization's own payment and complaint data would be the best source.
- **Payers' unclear payment status.** No source that addresses it directly was found.
- **Personal data rules.** No page could be opened: the legislation.gov.uk page returned an error, and the European Commission and UK regulator pages refused access. From memory and **unverified**: the EU General Data Protection Regulation limits personal data to what is necessary. A privacy expert should confirm.
- **Official text of the Indian directions.** Two Reserve Bank of India pages opened without the text.
- **Pages refused or unreadable**: Australian Taxation Office and Australian Securities and Investments Commission pages on missing payments, T-Mobile on misapplied payments, a US Commerce Department guide on invoice matching (all refused access); the Federal Reserve business payments report and the ANZ BPAY manual (PDF files with no reader available).
- **Project files**: a search of the repository found bill payment mentioned only in this case folder.
