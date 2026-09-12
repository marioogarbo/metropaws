# Guide 1 — Creating the MetroPaws Apple Developer Account (Organization)

**Who this is for:** the person who will own the account and has authority to
sign for MetroPaws — Sir Romy — with Mario assisting.

**What it covers:** creating the Apple Developer Program **Organization** account
and nothing else. Building and publishing the app is
[Guide 2 — iOS Release Guide](./IOS_RELEASE_GUIDE.md), and it cannot start until
this account exists.

**Verified:** 7 September 2026, against Apple's own enrollment documentation.

---

## Before you start: read this once

Three things about this process surprise people.

1. **Apple phones you.** This is not a web form you finish in ten minutes.
   Apple verifies the organization by calling the number you give them, and
   answering that call promptly is the difference between a week and a month.
2. **The name must match exactly.** Apple checks the legal entity name against
   the D-U-N-S record. "MetroPaws Wellness Club" and "MetroPaws Wellness Club
   Philippines, Inc." are different names to Apple, and a mismatch stops the
   application. **See Step 0 — there is a mismatch in our own records to fix
   first.**
3. **The account belongs to the company, not to a person.** Whoever's Apple
   Account is used becomes the Account Holder, and the Account Holder is the
   only person who can sign agreements and renew the membership. Choose that
   deliberately, and use a company email address — see Step 2.

**Cost:** US$99 per year, charged annually. It renews automatically, and if it
lapses the MetroPaws app is **removed from the App Store** until it is paid.

**Realistic timeline:** 3–5 business days to first contact from Apple, up to two
weeks in total. Some organizations wait longer. Start this before you need it.

---

## What you need to have ready

Gather all of this before opening the website. A half-filled application that
sits waiting on a document is the most common cause of delay.

| # | What | Notes for MetroPaws |
|---|---|---|
| 1 | **Legal entity name, exactly as registered** | `MetroPaws Wellness Club Philippines, Inc.` — must include the `, Inc.` Apple rejects trade names, DBAs, and branches; the entity must be able to sign contracts. |
| 2 | **D-U-N-S Number** (9 digits) | **We already have one** from the Google Play organization account. It is the same number — D-U-N-S is issued per legal entity by Dun & Bradstreet, not per platform. No need to apply again. |
| 3 | **A company email address on our own domain** | Must be `@metropaws.ph`. Apple requires the work email to match the organization's domain — a Gmail, Yahoo, or an address on another company's domain will not be accepted. **Create this first if it does not exist.** |
| 4 | **Company website** | `https://metropaws.ph` — must be publicly reachable and a real site. Apple explicitly rejects social-media links and near-empty placeholder pages. Ours is a full site, so this is fine. |
| 5 | **Headquarters phone number** | A number that will actually be answered during Philippine business hours. This is the number Apple calls. Las Piñas City, Metro Manila is our registered address. |
| 6 | **Authority to sign** | The person enrolling must be the owner/founder, an executive, a senior project lead, or an employee given that authority. If Sir Romy is the owner/founder, this is straightforward. |
| 7 | **A payment card that works internationally** | For the US$99 fee. A Philippine card that is not enabled for international transactions is a common stumbling block — check with the bank first. |
| 8 | **Business registration documents** | Not always requested, but Apple may ask, and **may require them notarized**. Have the SEC registration certificate and BIR 2303 scanned and ready. |

---

## Step 0 — Fix the name mismatch first (do not skip)

Apple matches the legal entity name against the D-U-N-S record character for
character. Right now MetroPaws states **two different names** in two places:

| Where | Name currently shown |
|---|---|
| Payment receipts sent to members | MetroPaws Wellness Club Philippines, **Inc.** |
| Privacy Policy, "Personal Information Controller" | MetroPaws Wellness Club |

**Do this in order:**

1. Look up what the **D-U-N-S record** actually says. Check the Google Play
   Console organization details, or look the company up in Dun & Bradstreet's
   own records. That name is the reference — not what we think it should be.
2. Confirm it matches the **SEC registration** exactly.
3. Make the Privacy Policy on the website say the same thing. (Mario's task —
   it is one line in the website code.)

If the D-U-N-S record is out of date or the address has changed, update it with
Dun & Bradstreet **before** applying to Apple. Their records can take days to
propagate, and Apple reads them as they are on the day they check.

---

## Step 1 — Create the company email address

If `@metropaws.ph` has no suitable mailbox yet, make one before anything else.

Suggested: `developer@metropaws.ph` or `apple@metropaws.ph`.

**Why a shared company address and not a personal one:** this mailbox receives
every Apple notice for the life of the app — renewal warnings, review results,
security alerts, expiring certificates. If it is tied to one person's private
email and that person leaves, or simply goes on leave, MetroPaws can lose access
to its own App Store listing. Recovering an Account Holder position from Apple is
slow and requires proving company ownership again.

Make sure at least two trusted people can reach this mailbox.

---

## Step 2 — Create the Apple Account

An "Apple Account" is what Apple used to call an Apple ID.

1. Go to **<https://account.apple.com>** and choose to create an account.
2. Use the **company email address from Step 1**, not a personal one.
3. Set a strong password and store it in the company password manager.
4. **Turn on two-factor authentication.** Apple will not let you enroll without
   it. It is mandatory, not optional.
   - Two-factor sends a code to a trusted device or phone number. **Use a
     company phone number that will still exist in two years**, and register a
     second trusted number if possible. Losing access to the only 2FA device is
     the single worst thing that can happen to this account.
5. Verify the email address when Apple sends the confirmation.

> **If Sir Romy already has a personal Apple Account** used for his own iPhone,
> do **not** reuse it for MetroPaws. Mixing a personal Apple Account with the
> company developer account tangles personal purchases and company legal
> agreements in one login, and it cannot be cleanly separated later.

---

## Step 3 — Start the enrollment

You can do this on the web or in Apple's own app. The web is easier for an
organization because documents are simpler to attach.

1. Go to **<https://developer.apple.com/programs/enroll/>**.
2. Sign in with the Apple Account from Step 2.
3. Read and agree to the **Apple Developer Agreement**.
4. When asked for **Entity Type**, choose **Company / Organization**.
   - This is the decision that matters most on the whole form. If you pick
     Individual, the App Store will show a **person's legal name** as the seller
     instead of MetroPaws, and converting afterwards is a separate support
     process.
5. Confirm you have **authority to sign** legal agreements for MetroPaws:
   - If Sir Romy is the owner/founder → choose that option.
   - If the person filling the form is *not* the owner → choose the other
     option and give a senior employee's details as the **Verification
     Contact**. Apple will call *that* person, not you, so tell them to expect
     it.

---

## Step 4 — Fill in the organization details

Enter these exactly as prepared:

| Apple's field | What to enter |
|---|---|
| **Legal Entity Name** | The full registered name including the entity type — e.g. `MetroPaws Wellness Club Philippines, Inc.` Not a shortened or trading version. |
| **D-U-N-S® Number** | The existing nine-digit number. |
| **Website** | `https://metropaws.ph` |
| **Headquarters Phone Number** | The number that will be answered. Include the country code (+63). |

Then submit.

---

## Step 5 — Answer Apple's verification call

This is where applications stall.

- Apple usually makes first contact in **3–5 business days**, and is expected to
  call within **two weeks**.
- The call comes from Apple Developer Program Support and may show as an
  international or withheld number. **Tell whoever answers the office phone to
  expect a call from Apple** and not to dismiss it as spam.
- They confirm the organization is real, that the person enrolling has authority
  to sign, and the details on the form.
- **Reply to any Apple call or email within 48 hours.** Slow replies push the
  application back in the queue, and repeated missed contact can close it
  entirely.
- If Apple asks for **notarized** business documents, get them notarized in the
  Philippines (a notary public) and send exactly what was asked for — nothing
  extra.

**If two weeks pass with no contact:** reply to the enrollment email or contact
Apple Developer Support and quote the enrollment ID. Applications do get stuck,
and they generally stay stuck until you chase them.

---

## Step 6 — Pay and accept the licence agreement

1. Apple emails a confirmation with a link once verification passes. It goes to
   the Apple Account email from Step 2.
2. Follow that link, review the **Apple Developer Program License Agreement**,
   and accept it.
3. Pay the **US$99** annual fee.
4. Activation is usually within 24–48 hours of payment.

> **Not needed for MetroPaws:** the *Paid Applications Agreement*, US tax forms
> (W-8BEN-E), and bank account details. Those are only required to sell paid apps
> or use Apple in-app purchases. **The MetroPaws app is free** — memberships are
> paid through PayMongo in the member's browser, which Apple permits because the
> plan buys real-world veterinary and grooming services. Free apps ship under the
> standard licence agreement alone. This saves a genuinely tedious step, so don't
> let anyone add it "just in case."

---

## Step 7 — Add the team, and secure the account

Once the account is live, the Account Holder should add the people who need
access rather than sharing one login.

Go to **App Store Connect → Users and Access → invite**. Invitations expire
after **3 days**, so send them when the person is ready to accept.

| Role | Give it to | What they can do |
|---|---|---|
| **Account Holder** | Sir Romy only | Everything, including signing agreements and renewing the membership. Only one person holds this. |
| **Admin** | A trusted second person | Almost everything except contracts, tax and banking. **Have at least one**, so the company is not locked out if the Account Holder is unreachable. |
| **App Manager** | Mario | Upload builds, edit the listing, manage TestFlight, submit for review. This is the right level for the developer — everything needed to ship, without contract access. |
| **Developer** | Additional developers later | Upload builds and use TestFlight. No listing edits. |
| **Marketing** | Whoever handles the store listing copy and screenshots | Listing metadata only. |

**Security, briefly but seriously:**

- Never share the Account Holder login. Add people as users instead.
- Keep the password in the company password manager, not in a chat message.
- Keep **two** 2FA trusted numbers registered.
- Diarise the renewal date. If the US$99 lapses, the app comes off the App Store.

---

## Done — what happens next

When the account is active you will be able to sign in to
**<https://appstoreconnect.apple.com>** and see an empty account with no apps.
That is the correct end state for this guide.

Hand over to Mario and [Guide 2 — iOS Release Guide](./IOS_RELEASE_GUIDE.md),
which covers registering the app, building it on a Mac, TestFlight, and
submitting for review.

---

## Troubleshooting

| Problem | What it means | What to do |
|---|---|---|
| "We were unable to verify your D-U-N-S Number" | The name or address on the form does not match Dun & Bradstreet's record. | Look up the exact D-U-N-S record and copy it character for character. Update the record with D&B if it is wrong, then wait for it to propagate. |
| Apple asks for notarized documents | Normal for some regions. | Get SEC registration / BIR 2303 notarized locally. Send only what was requested. |
| No contact after two weeks | The application is stuck in the queue. | Reply to the enrollment email quoting the enrollment ID, or contact Apple Developer Support. Chase it; it will not resolve itself. |
| Enrolled as Individual by mistake | The App Store will show a personal name as the seller. | Contact Apple Developer Support to convert to Organization. It is a separate process and takes time — which is why Step 3.4 matters. |
| Payment card declined | Usually a Philippine card not enabled for international transactions. | Ask the bank to enable international/online payments, or use a different card. |
| Lost access to 2FA device | Serious. | Start Apple's account recovery immediately. This can take days and may require proving company ownership — which is why two trusted numbers should be registered. |

---

## Sources

Verified 7 September 2026:

- [Apple Developer Program — Enrollment requirements](https://developer.apple.com/help/account/membership/program-enrollment)
- [Apple Developer Program — D-U-N-S Number](https://developer.apple.com/help/account/membership/D-U-N-S/)
- [Become a member — Apple Developer Program](https://developer.apple.com/programs/enroll/)
- [Apple Developer Program roles](https://developer.apple.com/help/account/manage-your-team/roles/)
- [App Store Connect — Role permissions](https://developer.apple.com/help/app-store-connect/reference/account-management/role-permissions/)
- [App Store Connect — Sign and update agreements](https://www.developer.apple.com/help/app-store-connect/manage-agreements/sign-and-update-agreements)
- [App Store Connect — Provide tax information](https://developer.apple.com/help/app-store-connect/manage-tax-information/provide-tax-information/)
- [App Store Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
