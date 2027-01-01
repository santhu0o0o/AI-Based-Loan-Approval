// What an applicant does after a "likely approved" result to actually get the money.
// The steps follow the usual retail-loan process at Indian banks and NBFCs. Exact
// documents, fees and timelines vary by lender, so the copy always says "usually".

const isYes = (v) => String(v ?? '').trim().toLowerCase() === 'yes';

/** Documents to collect, grouped, tailored to the applicant's answers. */
export function claimDocuments(answers = {}) {
  const selfEmployed = isYes(answers.self_employed);
  const hasCoapplicant = Number(answers.coapplicant_income) > 0;
  const married = isYes(answers.married);

  const groups = [
    {
      id: 'kyc',
      title: 'Identity and address (KYC)',
      items: [
        'PAN card (compulsory for every loan)',
        'Aadhaar card, or passport / voter ID / driving licence',
        'Proof of current address, such as a utility bill under 3 months old or a rent agreement',
        '2 to 4 recent passport-size photographs',
        'The lender’s signed application form',
      ],
    },
    selfEmployed
      ? {
          id: 'income',
          title: 'Income proof (self-employed)',
          items: [
            'Income Tax Returns for the last 2 to 3 years, with the computation of income',
            'Profit & loss statement and balance sheet for 2 to 3 years, CA-certified or audited',
            'Business bank account statements for the last 12 months',
            'Personal bank account statements for the last 6 months',
            'Business proof: GST registration, Udyam / shop and establishment certificate, or partnership deed',
          ],
        }
      : {
          id: 'income',
          title: 'Income proof (salaried)',
          items: [
            'Salary slips for the last 3 months',
            'Form 16 or ITR for the last 2 years',
            'Bank statement for the last 6 months showing your salary credits',
            'Employment proof: appointment letter or employee ID card',
          ],
        },
    {
      id: 'property',
      title: 'Property papers (for a home or property loan)',
      items: [
        'Sale agreement or allotment letter from the builder',
        'Title deed and the chain of previous ownership documents',
        'Approved building plan and the occupancy / completion certificate',
        'Encumbrance certificate showing the property has no other loan on it',
        'Receipts for any down payment you have already made',
      ],
    },
  ];

  if (hasCoapplicant) {
    groups.push({
      id: 'coapplicant',
      title: married ? 'Co-applicant (your spouse or family member)' : 'Co-applicant',
      items: [
        'The same KYC documents as you (PAN, Aadhaar, address proof, photos)',
        'The same income proof as you, matching how they earn',
        'Proof of relationship if asked, such as a marriage certificate',
      ],
    });
  }
  return groups;
}

/** The ordered steps from "likely approved" to money in the account. */
export function claimSteps(answers = {}) {
  const selfEmployed = isYes(answers.self_employed);
  return [
    {
      id: 'lender',
      title: 'Choose a lender and apply formally',
      when: 'Day 1 to 3',
      summary:
        'This result is an estimate. To get the money you must apply to a real bank or a registered NBFC, which will make the final decision.',
      points: [
        'Compare at least 2 to 3 lenders on interest rate, processing fee (usually 0.25% to 2% of the loan), and prepayment rules.',
        'Ask each lender for its Key Fact Statement (KFS), which lists the full cost of the loan, including all fees, in one place.',
        'Apply on the lender’s official website, app, or branch. Your bank account’s own bank is often the quickest.',
        'Keep the application or reference number they give you.',
      ],
    },
    {
      id: 'documents',
      title: 'Submit your documents',
      when: 'Day 2 to 5',
      summary: 'Upload or hand in the documents in the checklist below. Missing papers are the most common cause of delay.',
      points: [
        'Self-attest (sign) every photocopy and carry the originals for checking.',
        'Make sure your name, date of birth and address match across PAN, Aadhaar and bank records.',
        selfEmployed
          ? 'Keep your CA’s contact handy. Lenders often call to confirm your ITR and financial statements.'
          : 'Tell your HR team a lender may call to confirm your employment.',
      ],
    },
    {
      id: 'verification',
      title: 'Verification and credit check',
      when: 'About 3 to 7 working days',
      summary: 'The lender checks that everything you said is true and that you can repay.',
      points: [
        'They pull your credit report (CIBIL or another bureau). Check yours first for free and fix any errors.',
        selfEmployed
          ? 'An officer may visit your business and home address.'
          : 'They verify your job with your employer and may visit your home address.',
        'For property loans, the lender’s lawyer checks the title and an engineer values the property.',
        'Answer calls from the lender promptly and send any extra documents they ask for on the same day.',
      ],
    },
    {
      id: 'sanction',
      title: 'Get and review the sanction letter',
      when: '1 to 2 days after verification',
      summary: 'The sanction letter is the lender’s formal approval. Read it carefully before you accept.',
      points: [
        'Check the sanctioned amount, interest rate (fixed or floating), tenure and EMI against what you were told.',
        'Look for the processing fee, insurance, foreclosure / prepayment charges and late-payment penalties.',
        'Note the validity date. Sanction letters usually expire in 3 to 6 months.',
        'If anything differs from the KFS, ask the lender to explain or correct it before signing.',
      ],
    },
    {
      id: 'agreement',
      title: 'Sign the loan agreement',
      when: '1 to 3 days after you accept',
      summary: 'You sign the final contract and set up how your EMI will be paid.',
      points: [
        'Read the full agreement and keep a signed copy. You are entitled to one.',
        'Pay the processing fee and stamp duty only through the lender’s official channels, and get a receipt.',
        'Set up the EMI auto-debit (NACH / e-mandate) from the account you will keep funded.',
        'Insurance bundled with the loan is usually optional. You can decline it or buy your own.',
        'For property loans, the original property papers are deposited with the lender, and the loan is registered on the property.',
      ],
    },
    {
      id: 'disbursement',
      title: 'Disbursement: the money is released',
      when: 'About 2 to 7 working days after signing',
      summary: 'The lender pays out the loan and sends you a disbursement letter.',
      points: [
        'Personal loans are paid into your bank account. Home and property loans are usually paid straight to the seller or builder.',
        'Under-construction homes are often paid in parts, as building work progresses.',
        'Check that the disbursed amount matches the sanction letter, minus any fees you agreed to.',
        'Interest starts from the disbursement date, so your first EMI may include some extra (pre-EMI) interest.',
      ],
    },
    {
      id: 'after',
      title: 'After you receive the loan',
      when: 'From your first EMI',
      summary: 'Good habits now protect your credit score for the next loan.',
      points: [
        'Download the repayment schedule and keep the sanction letter, agreement and receipts safe.',
        'Keep enough money in the account before each EMI date. A bounced EMI hurts your credit score and costs a penalty.',
        'Check your credit report after 1 to 2 months to make sure the loan shows correctly.',
        'Part-prepay when you can. For floating-rate loans taken by individuals for personal (non-business) use, RBI rules do not allow a prepayment penalty.',
        'When the loan is closed, collect the No Objection Certificate (NOC) and any original property papers.',
      ],
    },
  ];
}

export const CLAIM_WARNINGS = [
  'No one can “guarantee” approval for a fee. Never pay an agent or caller to get your loan passed.',
  'Pay fees only to the lender’s own bank account or official app, never to a personal account or UPI ID.',
  'Never share OTPs, your net-banking password or your card PIN, even with someone who says they are from the bank.',
  'Check that the lender is a bank or an RBI-registered NBFC before you hand over documents.',
];
