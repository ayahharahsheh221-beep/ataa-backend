# Al al-Bayt University

## Prince Al Hussein bin Abdullah College for Information Technology

### Computer Science Department

**Course:** Software Engineering (901341)\
**Project-Based Learning (PBL) -- First Semester 2026/2027**\
**Stage 1:** Analysis and Requirements (Mini-SRS & Use Case Diagram)

**Project Idea:** Idea #11 -- Mini Donation & Needy Family Sponsorship
System\
**Domain:** Finance & Administration\
**Section:** S2\
**Team Name:** The Engineers 3\
**Team Leader:** ايه عبد الله مفلح العنزي

## Team Members

1.  **ايه عبد الله مفلح العنزي** --- 2350908001 --- Team Leader ---
    Testing, QA & Documentation
2.  **ايه احمد عبد الكريم** --- 2200902152 --- Analysis & Use case
    modeling (SRS)
3.  **مايا عبد الناصر محمد حسب الله** --- 2200902256 --- System
    Architecture & Database Design (ER)
4.  **ايه عمر محمد الحراحشه** --- 2100908106 --- Backend CRUD & Business
    logic
5.  **نور حمزه ساكب عيشه** --- 2200901246 --- Fronted UI & User flow

**Course Instructor:** Prof. Omar Shatanwi\
**Submission Date:** November 26, 2026

------------------------------------------------------------------------

# Stage 1: Analysis and Requirements

## Project Idea

Mini Donation & Needy Family Sponsorship System

## Problem Statement

Some small charitable organizations struggle with managing data about
families in need and organizing donation campaigns. Many of these
organizations still rely on traditional methods---such as paper records
or messaging apps---to track information about beneficiaries and donors.
This approach often leads to data loss, errors, or even unauthorized
changes to recorded donation amounts.

Furthermore, in the event of a natural or man-made disaster, all data
could be lost due to the lack of backup copies. Additionally, it is
difficult to track the total amount of donations collected, the
remaining amount for each family, and the details of individual donors
and their contributions.

Consequently, there is a need for an electronic system that can organize
data on families in need, manage donation campaigns, record donor
contributions, and provide a way to monitor the funds collected and the
remaining balances.

## System Scope

The objective of the "Mini Donation & Needy Family Sponsorship System"
is to provide an online platform that assists small-scale charitable
organizations in managing data about families in need and organizing
donation campaigns in an efficient and structured manner.

The system allows administrators to add and update information about
families in need, manage donation campaigns, and specify the required
amount for each family. It also enables donors to view available
campaigns and register their contributions. The system automatically
updates the total amount of donations collected and the remaining amount
for each campaign.

Furthermore, it provides reports that help administrators track
donations and individual donor contributions. The scope of the system is
limited to the digital management of data, campaigns, and donations. It
does not include the physical distribution of aid to families or bank
transfers.

## SDLC Model -- Incremental Model

We will use the Incremental Model to develop the "Mini Donation & Needy
Family Sponsorship System." Instead of developing the entire system at
once, we will divide it into smaller components. Each component will be
developed and tested before adding the next one, continuing this process
until the system is complete.

We have chosen this model because it allows the system to be developed
and tested gradually. We can begin by developing the user login
functionality and managing data about needy families, followed by
managing donation campaigns. Next, we will add the functionality for
recording donations and tracking the amounts collected and remaining.
Finally, we will add a reporting feature for the administrator.

This model also helps detect errors early and allows us to make changes
and improvements to the system throughout the development process.

## Actors

In our project, there are two primary types of users:

1.  **Administrator:** Responsible for adding and updating information
    about families in need, managing donation campaigns, and monitoring
    donations and reports.
2.  **Donor:** Able to view available donation campaigns and register
    their donations.

## Expected Database Tables

  -----------------------------------------------------------------------
  Table                   Purpose                 Main Fields
  ----------------------- ----------------------- -----------------------
  Users                   Accounts and roles of   `id_user`, `full_name`,
                          administrators and      `username`, `password`,
                          donors                  `phone`, `role`

  Families                Data of the families in `id_family`,
                          need                    `family_name`,
                                                  `case_description`,
                                                  `members_count`,
                                                  `city`, `status`

  Campaigns               Donation campaigns and  `id_campaign`,
                          their amounts           `id_family`, `title`,
                                                  `target_amount`,
                                                  `collected_amount`,
                                                  `remaining_amount`,
                                                  `deadline`, `status`

  Donations               Donations made by       `id_donation`,
                          donors to campaigns     `id_campaign`,
                                                  `id_user`, `amount`,
                                                  `donation_date`,
                                                  `status`
  -----------------------------------------------------------------------

The system is expected to use four related tables to store users,
families, campaigns, and donations.

## Functional Requirements (FRs)

### FR-1: Authentication & Roles

The system must allow administrators and donors to log in using their
account credentials. It must verify the validity of these credentials
before granting access. Each user must be granted access according to
their assigned permissions.

**Acceptance Criterion:** A user with valid credentials is given access
that matches their role (Administrator or Donor), while invalid
credentials or unauthorized access are rejected with a clear message.

### FR-2: Browse & Search (Read)

The system must allow donors to view and search available donation
campaigns (for example, by name or status) and the details of each
campaign, including information about the families in need, the target
amount, the amount already collected, and the remaining balance.

**Acceptance Criterion:** The campaigns that match the donor's search
are displayed correctly, showing the target amount, the collected
amount, and the remaining balance.

### FR-3: Book or Request (Create)

The system must allow an authenticated donor to create a new donation
for an available campaign by selecting the specific campaign and
entering the amount they wish to contribute. The system will then save
the donation record and link it to both the donor and the selected
campaign.

**Acceptance Criterion:** After a donor submits a donation, a new
donation record is saved in the database, linked to the donor and the
selected campaign, and a confirmation message is shown.

### FR-4: Modify or Update (Update)

The system must allow donors to modify or cancel their donations.
Furthermore, whenever a donation is modified or cancelled, the system
must update the donation status and the total amounts associated with
the campaign.

**Acceptance Criterion:** When a donation is modified or cancelled, its
status is updated in the database and the campaign's collected and
remaining amounts change correctly.

### FR-5: Manage & Reports (Manage / Delete)

The system must allow the administrator to manage records of families in
need and donation campaigns, including adding, editing, and deleting
data. Furthermore, it must provide reports and summaries showing
information about campaigns, donations, and the total amounts collected.

**Acceptance Criterion:** The administrator's additions, edits, and
deletions of families and campaigns are saved in the database, and the
reports show the current records and totals.

## Non-Functional Requirements (NFRs)

### NFR-1: Usability

The system must feature user-friendly and well-organized interfaces,
enabling users to interact with the system easily and perform its core
functions without difficulty. It must also provide clear messages to
alert users about errors or confirm successful operations.

**Verification:** A test user can complete the main steps, such as
signing in, finding a campaign, and making a donation, easily and
without confusion, with clear messages for errors and successful
actions.

### NFR-2: Performance

The system must respond to and process user requests promptly, such as
opening campaign pages, viewing campaign details, searching for
campaigns, recording donations, and updating donation amounts, without
noticeable delays.

**Verification:** Opening campaign pages, searching, recording a
donation, and updating the amounts respond within a few seconds, with no
noticeable delay.

### NFR-3: Security

The system must provide data protection for users, families in need, and
donations. Access to information, including the ability to modify it,
must be restricted to authorized individuals. Furthermore, the system
must ensure that each user can only access the functions permitted by
their assigned access rights.

**Verification:** A donor who tries to open the administrator's pages,
or to change families and campaigns, is blocked and shown a clear
message.

### NFR-4: Reliability

The system must operate correctly and reliably, maintain data accuracy,
and ensure that no information is lost or incorrect results are produced
during various operations. It must also ensure that information related
to users, families in need, and donations is not lost during system
operations.

**Verification:** The data about users, families, and donations stays
accurate and complete after adding, editing, and deleting records, and
an invalid or incomplete entry is not saved.

## Use Case Diagram

**Figure 1:** Use Case Diagram for the Mini Donation & Needy Family
Sponsorship System (shown on page 8 of the original PDF).

The diagram displays two actors: the Donor and the Administrator. These
actors are positioned outside the system boundary. Inside the boundary,
there exist five use cases. Each use case corresponds to a functional
requirement labeled FR-1 through FR-5.

The Donor signs in, explores the campaigns, submits a donation, and has
the option to modify or cancel that donation later. The Administrator
signs in and oversees the families, the campaigns, and the reports.

When a donation is made (UC-3), the system always includes updating the
campaign totals include, because the collected and remaining amounts
must shift with each donation. When a donation is cancelled (UC-4), the
system may extend to reversing the campaign amount extend. This reversal
happens only when a donation is cancelled, not every time a donation is
modified.

### Use Cases in the Diagram

-   **UC-1 (FR-1):** Sign In & Role Check
-   **UC-2 (FR-2):** Browse & View Campaigns
-   **UC-3 (FR-3):** Make Donation
    -   `<<include>>` Update Campaign Totals
-   **UC-4 (FR-4):** Modify / Cancel Donation
    -   `<<extend>>` Reverse Campaign Amount
-   **UC-5 (FR-5):** Manage Families, Campaigns & Reports

## Requirements Traceability Matrix

  -----------------------------------------------------------------------
  Use Case          Actor             Requirement       Relationship in
                                                        the Diagram
  ----------------- ----------------- ----------------- -----------------
  UC-1: Sign In &   Donor,            FR-1              Association
  Role Check        Administrator                       

  UC-2: Browse &    Donor             FR-2              Association
  View Campaigns                                        

  UC-3: Make        Donor             FR-3              `<<include>>`
  Donation                                              Update Campaign
                                                        Totals

  UC-4: Modify /    Donor             FR-4              `<<extend>>`
  Cancel Donation                                       Reverse Campaign
                                                        Amount

  UC-5: Manage      Administrator     FR-5              Association
  Families,                                             
  Campaigns &                                           
  Reports                                               
  -----------------------------------------------------------------------

Each use case in the diagram corresponds to one FR in the SRS, and each
FR is covered by one use case.

## Contribution Record

**ايه احمد عبد الكريم**\
**2200902152** --- Took the main role for this stage which is Analysis
and use case role (SRS).

The rest of the team supported her to do her role in it's way by
feedback.
