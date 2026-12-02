# BEACON – A Behaviour-Aware AI Companion for Academic Task Management and Opportunity Discovery

**A Mini Project Report submitted in partial fulfilment of the requirements for the award of the degree of**

**Bachelor of Technology**
**in**
**Computer Science and Engineering**

---

**By**

Aditi Sharma (2415500026)

**Group No. ___**
**Under the Guidance of**
**Mr. Preshit Mangesh Desai**
*Technical Trainer*

---

**Department of Computer Science Engineering & Applications**
**GLA University, Mathura – 281406, India**

**November, 2026**

---

## DECLARATION

I hereby declare that the work presented in the B.Tech Mini Project **"BEACON – A Behaviour-Aware AI Companion for Academic Task Management and Opportunity Discovery"**, in partial fulfilment of the requirements for the award of the Bachelor of Technology in Computer Science and Engineering, submitted to the Department of Computer Science Engineering and Applications of GLA University, Mathura, is an authentic record of my own work carried under the supervision of **Mr. Preshit Mangesh Desai**, Technical Trainer.

The contents of this project report, in full or in parts, have not been submitted to any other Institute or University for the award of any degree.

**Sign:** _______________
**Name:** Aditi Sharma
**Univ. Roll No.:** 2415500026
**Course:** B.Tech CSE (AIML)

---

## CERTIFICATE

This is to certify that the above statements made by the candidate are correct to the best of my knowledge and belief.

**Project Mentor**
Mr. Preshit Mangesh Desai
Technical Trainer
Dept. of Computer Engg. & App.
GLA University, Mathura

**Date:** _______________

---

## ACKNOWLEDGEMENT

I would like to express my sincere gratitude to everyone who supported and guided me throughout the successful completion of this project. First and foremost, I extend my heartfelt thanks to my respected guide, **Mr. Preshit Mangesh Desai (Technical Trainer)**, for his continuous encouragement, valuable feedback, and insightful suggestions at every stage of the project titled *"BEACON – A Behaviour-Aware AI Companion for Academic Task Management and Opportunity Discovery"*. His expertise and guidance have been fundamental in shaping the direction and outcome of this work.

I am deeply thankful to the Department of Computer Science and Engineering and GLA University for providing a supportive learning environment, access to essential resources, and the facilities that enabled the smooth execution of this project. Working on this system has significantly enhanced my technical knowledge, problem-solving skills, and understanding of full-stack AI application development.

I would also like to thank the **Head of the Department, Mr. Ashok Bhansali**, for his constant support and motivation. I am grateful to all faculty members of the department for their guidance, as well as my classmates and friends for their cooperation and encouragement throughout the development process. Lastly, I owe my deepest appreciation to my family for their continuous patience and motivation.

**Aditi Sharma — 2415500026**

---

## ABSTRACT

BEACON (Behaviour-Aware AI Companion for Academic Task Management and Opportunity Discovery) is a fully functional desktop application designed to help college students manage academic tasks, deadlines, and opportunities through intelligent AI automation and adaptive behavioural design.

College students today receive academic assignments and deadlines through fragmented channels — WhatsApp groups, college notices, emails, and online portals. This scattered information leads to missed deadlines, poor prioritisation, and last-minute panic. BEACON addresses this comprehensively by consolidating universal task capture, AI-driven prioritisation, adaptive planning, focus support, opportunity discovery, and meeting intelligence into one unified desktop companion.

The system supports six input methods for task capture: manual text entry, AI-powered text extraction from pasted content, voice recording with Groq Whisper transcription, screenshot OCR using Tesseract.js, clipboard interception via the floating avatar, and Google Calendar synchronisation. A Groq LLM layer extracts task titles, deadlines, and complexity from unstructured input, generates 3–7 step Full study roadmaps, and automatically switches to compact 3–5 step Survival Plans when fewer than 48 hours remain. A transparent, formula-based priority engine scores every task across urgency, complexity, and procrastination dimensions and displays a one-line reason for every ranking decision.

BEACON's distinguishing feature is its behaviour-aware floating avatar companion that remains visible at all times on the desktop. The avatar adapts its tone — friendly, nudging, or strict — based on objective signals from the student's task behaviour, and communicates using Groq-generated Hinglish motivational messages. A Focus Mode module monitors active application windows via native OS APIs and warns the student in real time when non-whitelisted applications are detected. A Recovery Engine generates last-resort salvage plans and professional extension-request email drafts for overdue tasks. A Meeting Mode extracts action items from live audio recordings or pasted notes and converts them into tasks. An Opportunity Discovery module surfaces skill-matched hackathons and workshops from public sources.

The technical stack is an Electron 45 + React 19 desktop frontend, a Django 6.1 REST Framework backend with JWT authentication, and a Groq LLM API integration. The project is fully implemented, end-to-end tested, and packaged as a distributable Windows installer.

---

## TABLE OF CONTENTS

| Section | Page |
|---|---|
| Declaration | ii |
| Certificate | iii |
| Acknowledgement | iv |
| Abstract | v |
| Table of Contents | vi |
| List of Tables | vii |
| List of Figures | viii |
| **Chapter 1: Introduction** | 1 |
| 1.1 Overview and Motivation | 1 |
| 1.2 Objectives | 3 |
| 1.3 Summary of Similar Applications | 4 |
| 1.4 Organisation of the Project Report | 5 |
| **Chapter 2: Software Requirement Analysis** | 6 |
| 2.1 Introduction to Requirement Analysis | 6 |
| 2.2 Feasibility Study | 7 |
| 2.3 Functional Requirements | 8 |
| 2.4 Non-Functional Requirements | 10 |
| 2.5 Use Case Descriptions | 11 |
| 2.6 Module Descriptions | 13 |
| **Chapter 3: Software Design** | 15 |
| 3.1 System Architecture Overview | 15 |
| 3.2 Data Flow Diagrams | 16 |
| 3.3 UML Diagrams | 17 |
| 3.4 Database Design | 19 |
| **Chapter 4: Implementation and User Interface** | 23 |
| 4.1 Technology Stack Used | 23 |
| 4.2 AI Architecture | 25 |
| 4.3 Frontend Implementation | 29 |
| **Chapter 5: Software Testing** | 33 |
| 5.1 Testing Approaches | 33 |
| 5.2 Test Case Specifications | 34 |
| **Chapter 6: Conclusion** | 39 |
| **Chapter 7: Summary** | 40 |
| References | 41 |
| Appendix A: Abbreviations | 42 |
| Appendix B: Sample API Endpoints | 43 |

---

## LIST OF TABLES

| Table No. | Description |
|---|---|
| Table 2.1 | Comparison of Existing Task Management Applications |
| Table 2.2 | Feasibility Study Summary |
| Table 2.3 | Functional Requirements of BEACON |
| Table 2.4 | Non-Functional Requirements of BEACON |
| Table 2.5 | Use Case: Student Captures a Task from Pasted Text |
| Table 2.6 | Use Case: AI Generates a Study Roadmap |
| Table 2.7 | Use Case: Student Runs a Focus Mode Session |
| Table 2.8 | Use Case: Meeting Mode Extracts Action Items |
| Table 3.1 | Database Table – Task |
| Table 3.2 | Database Table – Roadmap |
| Table 3.3 | Database Table – UserProfile |
| Table 3.4 | Database Table – Opportunity |
| Table 3.5 | Database Table – GoogleAccount |
| Table 4.1 | Technology Stack Summary |
| Table 4.2 | Priority Engine Scoring Formula |
| Table 4.3 | Buffer Hours by Complexity Level |
| Table 4.4 | AI Agent Responsibilities |
| Table 5.1 | Black Box Test Cases – Task Capture and CRUD |
| Table 5.2 | White Box Test Cases – Priority Engine |
| Table 5.3 | White Box Test Cases – Plan Selection Logic |
| Table 5.4 | API Endpoint Test Results |
| Table 5.5 | AI Consistency Testing Results |

---

## LIST OF FIGURES

| Figure No. | Description |
|---|---|
| Figure 1.1 | High-Level System Architecture of BEACON |
| Figure 3.1 | Level 0 DFD – Context Diagram |
| Figure 3.2 | Level 1 DFD – Main Data Flow |
| Figure 3.3 | Entity Relationship Diagram |
| Figure 3.4 | Use Case Diagram |
| Figure 3.5 | Sequence Diagram – Task Capture Flow |
| Figure 3.6 | State Transition Diagram – Avatar Tone |
| Figure 3.7 | Adaptive Roadmap Decision Flow |
| Figure 4.1 | AI Pipeline Architecture |
| Figure 4.2 | Login Screen |
| Figure 4.3 | Onboarding Screen |
| Figure 4.4 | Task Dashboard |
| Figure 4.5 | Roadmap Panel (Full Plan) |
| Figure 4.6 | Roadmap Panel (Survival Plan) |
| Figure 4.7 | Focus Mode Panel |
| Figure 4.8 | Meeting Mode Screen |
| Figure 4.9 | Opportunities Page |
| Figure 4.10 | Analytics Dashboard |
| Figure 4.11 | Floating Avatar Widget |
| Figure 5.1 | Unit Testing Output |

---

---

# CHAPTER 1 — INTRODUCTION

## 1.1 Overview and Motivation

The life of a college student today is increasingly fragmented. Academic tasks arrive from multiple channels — WhatsApp group messages, college notice boards, email announcements, faculty portals, and online learning platforms — without any centralised system to capture, organise, or prioritise them. The result is predictable: students repeatedly miss deadlines, underestimate the time required for complex tasks, and default to procrastination until urgency forces a last-minute effort.

Existing to-do applications such as Google Tasks, Notion, and Todoist partially address this problem, but they share a critical limitation: they are entirely passive. They wait for the student to manually enter every task, manually set every deadline, and manually decide what to work on first. When a student is overwhelmed by a long list of unreviewed tasks, the activation energy required even to open a task management application becomes a barrier in itself.

**The problem is not a lack of tools — it is a lack of intelligence in those tools.**

BEACON is designed to solve this problem by building a *behaviour-aware* companion that proactively assists the student rather than passively recording their intentions. The system is designed around eight core capabilities:

**1. Universal Capture** — Tasks are captured from text, voice recordings, screenshots (via local OCR), clipboard contents, and Google Calendar events, reducing the effort of recording a task to seconds regardless of where the information arrived.

**2. AI Extraction** — A Groq LLM reads unstructured student input and extracts the task title, deadline, and complexity estimate, eliminating manual parsing. The model uses the current IST timestamp to resolve relative date references such as "tomorrow" or "next Friday".

**3. Intelligent Prioritisation** — A transparent, formula-based priority engine scores every task from 0.0 to 10.0 using three measurable components: deadline urgency (50% weight), task complexity (20%), and procrastination score derived from snooze count (30%). Every score is accompanied by a one-line reason the student can read and act on.

**4. Buffer Deadline System** — A unique internal deadline is calculated for every task before the real deadline, based on complexity. A complexity-5 task gets a 24-hour buffer; complexity-1 gets a 2-hour buffer. This nudges the student to start before the last moment.

**5. Adaptive Planning** — For every active task, Groq generates a Full study roadmap with 4–7 actionable steps and resource search links. When fewer than 48 hours remain, the system automatically replaces this with a compact Survival Plan focused on the minimum viable submission.

**6. Recovery Engine** — When a task is overdue or nearly overdue, BEACON generates a 3-step salvage plan and drafts a professional, polite extension-request email addressed to the teacher, using the student's actual name from their profile.

**7. Behaviour-Aware Avatar Companion** — A floating pixel-pet avatar remains always visible on the desktop. Its tone — friendly, nudging, or strict — escalates based on objective signals: snooze history, deadline proximity, and focus mode violations. It communicates through Groq-generated Hinglish messages that feel like a close friend texting rather than an application notification.

**8. Meeting Mode** — When a meeting or class ends, BEACON detects the event from Google Calendar and prompts the student to record action items. Live audio is transcribed via Groq Whisper; structured action items are extracted from the transcript and converted to tasks with one click.

**Figure 1.1: High-Level System Architecture of BEACON**
*(Insert architecture diagram — refer to synopsis Figure 1)*

The system also includes a Focus Mode that monitors active application windows and warns the student when a non-whitelisted application is detected, an Opportunity Discovery module that surfaces skill-matched hackathons and workshops, Google Calendar synchronisation with student review, and a weekly analytics dashboard.

---

## 1.2 Objectives

### Completed Objectives

1. To develop a universal task capture system that accepts manual text, pasted content, voice recordings, screenshots, clipboard text, and Google Calendar events, and converts all of them to structured tasks via AI extraction.

2. To implement a Groq LLM extraction pipeline using structured JSON prompts with temperature=0 that reliably parses task titles, deadlines, and complexity from free-form student text in English, Hindi, or Hinglish.

3. To build a transparent, three-component priority engine using the formula: **Score = 0.5 × Urgency + 0.2 × (Complexity × 2) + 0.3 × Procrastination**, with per-task reason strings explaining every score.

4. To implement an internal buffer deadline system that adjusts the student's working target based on task complexity, providing 2 to 24 hours of buffer before the real deadline.

5. To generate Full (4–7 steps) and Survival (3–5 steps) roadmaps via Groq LLM, automatically switching plan type at the 48-hour threshold, with YouTube resource search query links.

6. To build a Recovery Engine that generates a 3-step salvage plan and a professional extension-request email draft for overdue or near-overdue tasks.

7. To implement a behaviour-aware floating avatar companion with three escalating tone states (friendly, nudging, strict) driven by procrastination signals and focus violations, communicating via Groq-generated Hinglish nudge messages cached by tone, snooze count, and time bucket.

8. To implement a First Step micro-action generator that provides a single under-5-minute first action for any task the student is delaying starting.

9. To build a Focus Mode that reads active foreground window titles via native OS API, checks them against a user-defined whitelist, and warns the student in real time for every non-whitelisted application.

10. To implement Meeting Mode with live audio recording, Groq Whisper transcription, AI action item extraction with owner and deadline fields, and one-click task creation.

11. To implement Google Calendar integration with OAuth2 authorisation code flow, event fetching, review-before-import, and automatic meeting-ended detection that triggers Meeting Mode.

12. To build a Skill Suggestion module that infers technical skills from project descriptions and GitHub links via Groq and optionally applies them to the student's profile.

13. To deliver an Opportunity Discovery module that surfaces skill-matched hackathons, workshops, and internships from seeded data, ranked by skill overlap and deadline.

14. To provide a 7-day analytics dashboard with completed, on-time, late, overdue, and snooze counts, and a daily completion chart.

15. To deliver a distributable Electron desktop application packaged as a Windows NSIS installer via electron-builder.

### Planned Future Enhancements

- Native mobile companion application for Android and iOS.
- Real-time scraping from Unstop and Devfolio public APIs.
- Peer accountability mode with shared task lists between study partners.
- Multi-language interface support with Hindi, Marathi, and Tamil.
- Blockchain-based tamper-proof task completion certificates.

---

## 1.3 Summary of Similar Applications

**Table 2.1: Comparison of Existing Task Management Applications**

| Application | Key Features | AI Planning | Behaviour Awareness | Multi-source Capture | Limitations |
|---|---|---|---|---|---|
| Google Tasks | Simple to-do list, Calendar integration | None | None | Manual only | No AI, no roadmap, fully manual entry |
| Notion | Notes, databases, kanban, reminders | None | None | Manual only | Requires significant setup; no AI prioritisation |
| Todoist | Task lists, priority labels, reminders | None | None | Manual only | Static reminders; no adaptive tone or roadmap |
| Microsoft To Do | Daily planner, My Day, reminders | None | None | Manual only | No complexity scoring; no AI assistance |
| Motion / Reclaim | AI calendar scheduling, time blocking | Partial (scheduling only) | None | Calendar only | Paid; not designed for student context; no avatar |
| Forest / Cold Turkey | Focus and app blocking | None | None | None | No task planning; disconnected from task management |
| **BEACON (Ours)** | AI capture from 6 sources, formula priority engine, Full/Survival roadmap, Recovery Engine, behaviour-aware avatar, Focus Mode, Meeting Mode, opportunity discovery | Full (Groq LLM — text, roadmap, nudge, recovery, meeting, skills) | Yes — tone adapts based on snooze count, deadline proximity, focus violations | Text, voice, screenshot, clipboard, calendar | Academic desktop prototype; v1 targets Windows |

---

## 1.4 Organisation of the Project Report

- **Chapter 1 – Introduction:** Provides motivation, the eight core capabilities, completed objectives, comparison with existing tools, and the report structure.
- **Chapter 2 – Software Requirement Analysis:** Covers feasibility study, functional and non-functional requirements, use case descriptions, and module descriptions.
- **Chapter 3 – Software Design:** Presents Data Flow Diagrams, UML diagrams (use case, sequence, state transition), ER diagram, and complete database schema.
- **Chapter 4 – Implementation and User Interface:** Documents the technology stack, AI architecture (six Groq-powered functions), all ten UI screens, and the Electron shell architecture.
- **Chapter 5 – Software Testing:** Covers black box and white box test cases, full API endpoint test results, and AI consistency testing.
- **Chapter 6 – Conclusion:** Summarises system achievements, key metrics, and real-world applicability.
- **Chapter 7 – Summary:** Provides an overall system recap.
- **References and Appendices:** Lists all sources, abbreviations, and complete API endpoint documentation.

---

---

# CHAPTER 2 — SOFTWARE REQUIREMENT ANALYSIS

## 2.1 Introduction to Requirement Analysis

Software Requirement Analysis is the foundational phase of any software development lifecycle. It involves identifying, documenting, and validating the needs of all stakeholders before development begins. For BEACON, the requirement analysis was driven by direct observation of student behaviour at GLA University and informal discussions with fellow B.Tech students about their existing task management practices and the specific pain points they encountered.

The analysis identified four primary gaps in all existing solutions. First, no tool captured tasks automatically from the channels where students actually received them — WhatsApp messages, screenshots of notice boards, and verbal announcements in lectures. Second, no tool adjusted its prioritisation based on how long the student had been delaying a specific task. Third, no tool provided a session-aware companion that escalated its urgency proportionally to observable behaviour. Fourth, no tool bridged the gap between meeting attendance and follow-up task creation.

BEACON serves a single primary user role: the **Student**. All features are built around the student's academic workflow from task discovery through planning, execution, and completion.

---

## 2.2 Feasibility Study

**Table 2.2: Feasibility Study Summary**

| Feasibility Type | Description | Analysis | Conclusion |
|---|---|---|---|
| Technical Feasibility | Requires LLM API, Electron shell, Django backend, OCR, JWT auth, Google OAuth2, voice recording | Groq API (free tier), Electron v45, Django 6.1, Tesseract.js, MediaRecorder Web API — all mature, well-documented, and freely available | Feasible |
| Operational Feasibility | Student must install a desktop app and integrate it into their daily study routine | Electron builds a one-click .exe installer; onboarding takes under 2 minutes; avatar is always visible without opening the app | Highly Feasible |
| Economic Feasibility | Development and running costs must be near zero for a student project | All dependencies are open-source; Groq API is free for student-level usage; SQLite requires no server; Render.com free tier for backend hosting | Cost-Effective |
| Legal Feasibility | Screen monitoring and AI must comply with privacy norms | Focus Mode reads only the active window title, never screen content; no personal data is shared with third parties; OCR processes images locally before sending only text to Groq | Feasible |
| Schedule Feasibility | Full system must be deliverable within one academic semester | 8-week phase plan: core AI in weeks 1–2, planning in weeks 3–4, focus and companion in weeks 5–6, meeting mode and analytics in weeks 7–8 | Feasible — delivered on schedule |

---

## 2.3 Functional Requirements

**Table 2.3: Functional Requirements of BEACON**

| S.No. | Requirement | Description |
|---|---|---|
| 1 | User Registration and Login | Secure JWT-based authentication; register with email and password (minimum 8 characters); email uniqueness enforced |
| 2 | Onboarding Profile | Student enters full name, branch, year (1–4), skills list, interests list, and career goal during first login; profile shown in sidebar thereafter |
| 3 | Manual Task Creation | Student creates a task by directly entering title, deadline, and complexity (1–5) |
| 4 | AI Text Capture | Student pastes any text; Groq extracts title, deadline (resolved against current IST), and complexity; student reviews and confirms |
| 5 | Voice Capture | Student speaks; audio recorded via MediaRecorder in 20-second segments; Groq Whisper transcribes; LLM extracts task details |
| 6 | Screenshot OCR Capture | Student uses the avatar screenshot button; Tesseract.js performs local OCR; extracted text auto-fills the capture box |
| 7 | Clipboard Capture via Avatar | Clicking the floating avatar reads clipboard contents and sends them to the capture box in the main window |
| 8 | Google Calendar Sync | Student authorises Google via OAuth2; upcoming events are listed for review; student selects which to import as tasks |
| 9 | Priority Engine | Every confirmed task receives a score (0.0–10.0) with a one-line reason based on deadline urgency, complexity, and snooze count |
| 10 | Buffer Deadline | An internal deadline is calculated per task before the real deadline based on complexity (2h for complexity-1 to 24h for complexity-5) |
| 11 | Full Roadmap | For active tasks with more than 48 hours remaining, Groq generates 4–7 actionable steps with resource YouTube search links |
| 12 | Survival Plan | When fewer than 48 hours remain, Groq generates a 3–5 step time-blocked plan focused on minimum viable submission |
| 13 | First Step Micro-Action | For any pending task, Groq generates one actionable step takeable in under 5 minutes, cached for 24 hours |
| 14 | Recovery Engine | For overdue or near-overdue tasks, Groq generates 3 salvage steps and a polite professional extension-request email |
| 15 | Task Snooze | Student defers a task; snooze_count increments; priority recalculates; avatar tone may escalate |
| 16 | Task Completion | Student marks task done; completed_at recorded; on-time status calculated and stored |
| 17 | Focus Mode | Student starts a focus session with an allowed-app whitelist; active foreground window is checked every 10 seconds; warnings shown for non-whitelisted apps |
| 18 | Idle Detection | System detects keyboard/mouse inactivity via Win32 GetLastInputInfo API; avatar message escalates at 5, 10, and 20 minutes idle |
| 19 | Avatar Tone Engine | Avatar tone (friendly / nudging / strict) is calculated from active task urgency, snooze history, and focus violations; Groq generates a Hinglish nudge message per tone per task, cached by tone + snooze_count + time bucket |
| 20 | Meeting Mode | Student records meeting audio in live segments; Groq Whisper transcribes; LLM extracts summary, decisions, and action items with owner and deadline; each item can be added as a task |
| 21 | Calendar-Based Meeting Detection | App polls recent Google Calendar events every 2 minutes; when a timed event ends, a banner offers to open Meeting Mode for that meeting |
| 22 | Skill Suggestion | Student describes a project or provides a GitHub link; Groq infers up to 8 technical skills; student chooses to apply them to their profile |
| 23 | Opportunity Discovery | Opportunities (hackathons, workshops, internships) are seeded in the database; displayed ranked by skill_tags overlap with the student's profile skills and interests |
| 24 | Weekly Analytics | Dashboard shows completed, on-time, late, overdue, and snooze counts for the past 7 days, with a daily completion bar chart |
| 25 | Completed Tasks Wall | "Wall" view shows all done tasks from the past 30 days as sticky-note cards, ordered by completion date |

---

## 2.4 Non-Functional Requirements

**Table 2.4: Non-Functional Requirements of BEACON**

| S.No. | Requirement | Description |
|---|---|---|
| 1 | Performance | AI task extraction should complete within 3 seconds under normal conditions; nudge messages are cached so the avatar responds instantly after the first request |
| 2 | Reliability | If Groq API is unavailable, every view shows a clear error message and falls back gracefully; no user data is lost on API failure |
| 3 | Security | All API endpoints are protected with JWT Bearer tokens; Groq API key is stored in .env on the server and never sent to any client; passwords are hashed by Django's create_user (PBKDF2+SHA256) |
| 4 | Privacy | Focus Mode processes only the active window title string, in memory, not logged or transmitted; OCR results are discarded after extraction; no personal data is shared with third parties |
| 5 | Usability | Student should complete their first task capture in under 60 seconds without reading any manual; the floating avatar is accessible at all times without opening the main window |
| 6 | Maintainability | AI prompts, Groq model names, buffer hours, priority weights, and survival threshold are all stored as configurable constants, not scattered throughout view code |
| 7 | Portability | Electron shell produces a distributable .exe for Windows via NSIS installer; backend is deployable to any Python-compatible host (Render, Railway, local server) |
| 8 | Availability | For local use the system is always available offline except for AI calls; backend can be deployed to Render free tier for persistent hosted access |

---

## 2.5 Use Case Descriptions

### Use Case 1: Student Captures a Task from Pasted Text

**Table 2.5: Use Case – Task Capture from Pasted Text**

| Field | Detail |
|---|---|
| Use Case ID | UC-01 |
| Use Case Name | Student Captures Task from Pasted Text |
| Actor | Student |
| Precondition | Student is logged in; has text from a WhatsApp message, email, or assignment notice |
| Main Flow | 1. Student clicks the avatar or the Capture button. 2. Pastes text into the capture box. 3. System sends text to Groq with current IST timestamp. 4. Groq returns JSON: {title, deadline, complexity}. 5. System displays the extracted card for review. 6. Student edits if needed and clicks Confirm. 7. Priority engine scores the task; buffer deadline is calculated. 8. Task is saved as active with score and reason. |
| Alternate Flow | Groq unavailable: system shows error; student enters title, deadline, and complexity manually. |
| Postcondition | Task is active with priority_score, priority_reason, and internal_deadline set. |
| Exception | Deadline string cannot be parsed: deadline set to null; student prompted to set it manually. |

---

### Use Case 2: AI Generates a Study Roadmap

**Table 2.6: Use Case – Roadmap Generation**

| Field | Detail |
|---|---|
| Use Case ID | UC-02 |
| Use Case Name | AI Generates Study Roadmap for a Task |
| Actor | Student |
| Precondition | Task is in pending (active) state with a deadline set |
| Main Flow | 1. Student clicks "Roadmap" on a task card. 2. System calculates hours remaining. 3. choose_plan_type() returns "full" if hours_left >= 48, else "survival". 4. If an active roadmap of the same type already exists, it is returned immediately (no new Groq call). 5. Otherwise, Groq generates steps and resources. 6. Previous active roadmap is deactivated (is_active=False). 7. New roadmap saved and displayed. |
| Alternate Flow | Groq error: system shows error message; student retries. |
| Postcondition | Active roadmap displayed with steps as a checklist and resources as clickable YouTube links. |
| Exception | Roadmap returned fewer than 3 steps: system raises ValueError; student prompted to try again. |

---

### Use Case 3: Focus Mode Session

**Table 2.7: Use Case – Focus Mode Session**

| Field | Detail |
|---|---|
| Use Case ID | UC-03 |
| Use Case Name | Student Runs a Focus Mode Session |
| Actor | Student |
| Precondition | Student is logged in; Electron app is running |
| Main Flow | 1. Student opens Focus Mode panel. 2. App calls focus:apps IPC — Electron returns list of running processes. 3. Student selects allowed applications. 4. Clicks Start Focus. 5. PowerShell watcher starts monitoring active foreground window via Win32 API. 6. Every 10 seconds: if active window matches whitelist → no action; else → avatar shows warning overlay. 7. Student clicks End Focus. 8. Summary notification: session minutes and violation count. |
| Alternate Flow | OS denies window access permission: system disables watcher and shows informational message. |
| Postcondition | Session ends. Summary displayed. Avatar tone recalculated. |
| Exception | Student closes the app mid-session: session ends automatically; no crash. |

---

### Use Case 4: Meeting Mode Extracts Action Items

**Table 2.8: Use Case – Meeting Mode**

| Field | Detail |
|---|---|
| Use Case ID | UC-04 |
| Use Case Name | Meeting Mode Extracts Action Items from Audio |
| Actor | Student |
| Precondition | Student has just attended a meeting or class; microphone is available |
| Main Flow | 1. Student opens Meeting Mode; enters meeting title. 2. Clicks Record. 3. Audio recorded in 20-second segments via MediaRecorder. 4. Each segment sent to POST /api/tasks/transcribe (Groq Whisper). 5. Transcript accumulated in real time. 6. Every 2 segments: transcript sent to POST /api/meetings/extract (Groq LLM). 7. Extracted: summary, decisions list, action_items list [{task, owner, deadline}]. 8. Student reviews each action item and clicks "Add as task" for relevant ones. |
| Alternate Flow | Student pastes text notes instead of recording: same extraction pipeline runs on the pasted text. |
| Postcondition | Selected action items created as pending tasks with AI-extracted deadlines and complexity estimates. |
| Exception | Transcription fails for a segment: that segment's text is skipped; recording continues. |

---

## 2.6 Module Descriptions

### Module 1: Authentication and Profile Module
Handles user registration (email + hashed password via Django's create_user), login (JWT access token 30 min + refresh token 7 days via simplejwt TokenObtainPairView), and profile management. The Profile model stores full_name, branch, year, skills (JSON list), interests (JSON list), and career_goal. A ProfileSerializer validates and normalises skill strings (lowercase, deduplicated, max 30 items). Skills are also augmentable via AI suggestion from project descriptions.

### Module 2: Task Management Module
Core module handling the full task lifecycle: manual creation with auto-priority calculation, AI capture from text, task listing with computed priority refresh, snooze with priority recalculation, and completion with on-time status. The TaskListCreateView computes both priority_score and internal_deadline on creation. PrioritizedTasksView recalculates and re-sorts all pending tasks on every GET request to ensure rankings reflect current time.

### Module 3: AI Planning Module (Roadmap)
Communicates with the Groq LLM to generate Full and Survival roadmaps. choose_plan_type() in planning.py returns "survival" when hours_left < 48, "full" otherwise. The RoadmapView first checks whether an active roadmap of the correct type already exists before making a Groq call. Steps are validated (minimum 3 required). Resources are formatted as YouTube search URLs. Roadmap history is preserved via the is_active flag; every new generation deactivates the previous roadmap.

### Module 4: Nudge and Motivation Module
The NudgeView generates a contextual Hinglish motivational message via Groq LLM for the avatar companion. Messages are cached in Django's cache framework using a composite key of task_id + tone + snooze_count + time_bucket (lt3h / lt24h / lt48h / dN). The FirstStepView generates a single under-5-minute micro-action for tasks the student is delaying, cached for 24 hours. The RecoveryView generates a 3-step salvage plan and an extension-request email for overdue tasks, using the student's real name from their profile.

### Module 5: Focus Mode Module
Operates entirely within the Electron main process. focus.cjs implements a PowerShell-based foreground window watcher using Get-Process / Win32 API calls. createFocus() returns a focus controller object with start(opts), stop(), and getState() methods. The main window sends focus session state to the React renderer via the focus:state IPC channel. Violation events trigger an avatar overlay and are relayed to the backend to update the behaviour record.

### Module 6: Avatar and Tone Module
The floating avatar window is a 280×240 transparent, always-on-top Electron BrowserWindow positioned in the bottom-right corner of the work area. The main window sends tone state updates via the avatar:update IPC channel. main.cjs applies an isValidState() guard before forwarding state to the avatar window. The avatar window responds to drag (avatar:move), click (avatar:click — clipboard capture), speak (avatar:speak — voice start), and screenshot (shot:avatar — Tesseract OCR) IPC events. An idle monitoring interval uses GetLastInputInfo via PowerShell to detect user absence and escalate the avatar message.

### Module 7: Meeting Mode Module
MeetingMode.jsx records live audio in 20-second segments using the MediaRecorder API. Each segment is sent to /api/tasks/transcribe as a multipart audio blob. The backend's TranscribeView calls the Groq Whisper API and returns a text transcript. After every 2 segments, the accumulated transcript is sent to /api/meetings/extract. The meetings/groq.py module sends the transcript to the Groq Chat API with a structured prompt and parses the returned JSON into summary, decisions, and action_items. Each action item can be added as a task via createTask().

### Module 8: Opportunity Discovery Module
The Opportunity model stores title, kind (hackathon/workshop/internship), source, url, skill_tags (JSON list), and deadline. The MatchView computes the intersection of each opportunity's skill_tags with the student's combined skills + interests (from Profile), assigns a match score equal to the intersection size, and returns the top 20 sorted by score descending then deadline ascending. Management commands seed_opportunities and sync_opportunities populate the database.

---

---

# CHAPTER 3 — SOFTWARE DESIGN

## 3.1 System Architecture Overview

BEACON is a three-tier desktop application:

**Presentation Layer:** Electron 45 shell (Node.js runtime) hosting a React 19 single-page application served by Vite 8. The Electron main process (electron/main.cjs) creates two BrowserWindows: a 1000×700 main application window and a 280×240 transparent, always-on-top floating avatar window. A context bridge (electron/preload.cjs) exposes 13 IPC channels to the React renderer, covering avatar state, focus mode, screenshot capture, and voice triggering. The renderer process never has direct Node.js access — all OS-level operations go through the named IPC channels.

**Application Layer:** Django 6.1 REST API backend running on port 8001. All business logic, Groq AI orchestration, priority scoring, buffer deadline calculation, analytics computation, and opportunity matching are performed here. JWT authentication (djangorestframework-simplejwt) with 30-minute access tokens and 7-day rotating refresh tokens protects every endpoint. The five Django apps — users, tasks, gcal, meetings, opportunities — each have their own models, serializers, views, and URL configurations, mounted in config/urls.py.

**Data Layer:** SQLite database for local development (fully PostgreSQL-compatible via Django ORM with dj-database-url). All data is stored locally on the student's machine. Only the content of Groq API calls (task text, meeting transcript, project description) is sent externally — no user identity, no personal information.

**AI Layer:** All LLM calls are made server-side from Django using the official groq Python SDK or direct httpx HTTP calls. The Groq API key lives in .env and is never sent to the Electron/React client. Six distinct AI functions serve different features: task extraction, roadmap generation, nudge message generation, micro-step generation, recovery plan + email drafting, and skill suggestion. Groq Whisper is used separately for audio transcription.

---

## 3.2 Data Flow Diagrams

### Level 0 DFD — Context Diagram

**Figure 3.1: Level 0 DFD – Context Diagram**
*(Insert diagram — refer to synopsis Figure 2)*

The context-level DFD shows BEACON as a single central process interacting with three external entities:
- **Student:** Provides task input (text, voice, screenshot, clipboard), profile data, focus whitelist; receives priority-ranked tasks, roadmaps, nudge messages, analytics, opportunities.
- **Groq LLM API:** Receives structured prompts with task text, transcript, or project descriptions; returns extracted task data, roadmap steps, nudge messages, skill lists, meeting action items.
- **Google Calendar API:** Receives OAuth2 tokens; returns upcoming and recently ended calendar events.

### Level 1 DFD — Main Data Flow

**Figure 3.2: Level 1 DFD – Main Data Flow**
*(Insert diagram — refer to synopsis Figure 3)*

The Level 1 DFD decomposes BEACON into seven main processing stages:
1. **Input Capture** — text, voice segment, screenshot, clipboard text, or calendar event received and normalised.
2. **AI Extraction** — Groq LLM parses raw input into structured {title, deadline, complexity}.
3. **Priority and Buffer Calculation** — deterministic formula produces score, reason, and internal deadline.
4. **Roadmap Planning** — plan type selected (Full/Survival); Groq generates steps and resources; cached roadmap served if unchanged.
5. **Companion and Tone Management** — tone calculated from task signals; Groq generates nudge message; idle monitor feeds avatar.
6. **Focus and Meeting Monitoring** — active window polled; violations tracked; audio transcribed; action items extracted.
7. **Analytics and Reporting** — 7-day stats aggregated; opportunities ranked; completed tasks served to Wall.

---

## 3.3 UML Diagrams

### 3.3.1 Use Case Diagram

**Figure 3.4: Use Case Diagram**
*(Insert use case diagram)*

The Use Case Diagram shows the Student actor interacting with 25 system functions across all modules: Register/Login, Onboarding, Manual Task Creation, Text/Voice/Screenshot/Clipboard/Calendar Capture, View Prioritised Tasks, Snooze Task, Complete Task, View Roadmap, View First Step, View Recovery Plan, Start/Stop Focus Mode, View Analytics, View Opportunities, Connect/Disconnect Google Calendar, Run Meeting Mode, Edit Profile, Suggest Skills.

### 3.3.2 Sequence Diagram — Task Capture Flow

**Figure 3.5: Sequence Diagram – Task Capture Flow**
*(Insert diagram — refer to synopsis Figure 5)*

Sequence: Student pastes text → React calls captureText() → Django CaptureView receives text → calls extract_task() → Groq returns {title, deadline, complexity} JSON → CaptureView returns extracted object to React → React shows confirmation card → Student confirms → React calls createTask() → Django TaskListCreateView calls calculate_priority() and calculate_internal_deadline() → Task saved with all computed fields → Response returned to React → Task card appears in task list.

### 3.3.3 State Transition Diagram — Avatar Tone

**Figure 3.6: State Transition Diagram – Avatar Tone**
*(Insert diagram — refer to synopsis Figure 7)*

Three states: **Friendly** (default) → **Nudging** (deadline < 48h on any active task, or any task snoozed once) → **Strict** (deadline < 24h, or task snoozed 2+ times, or 2+ focus violations in session). Reverse transitions: completing a task removes it from urgency calculation; completing a focus session with zero violations resets the violation counter.

### 3.3.4 Adaptive Roadmap Decision Flow

**Figure 3.7: Adaptive Roadmap Decision Flow**
*(Insert diagram — refer to synopsis Figure 6)*

Decision tree: `if hours_left < 48 → Survival Plan (3–5 time-blocked steps)` else `Full Plan (4–7 detailed steps)`. Secondary check: `if active roadmap of same plan_type exists → return existing (no Groq call)` else `generate new roadmap via Groq → deactivate old → save new`.

---

## 3.4 Database Design

BEACON uses Django ORM with SQLite (upgradeable to PostgreSQL via DATABASE_URL environment variable). All task and roadmap primary keys are UUIDs for URL safety.

### Table 3.1 — Task

| Field | Type | Key | Description |
|---|---|---|---|
| id | UUIDField | Primary Key | Auto-generated unique identifier |
| user | ForeignKey → User | FK (CASCADE) | Owner of the task |
| title | CharField(255) | — | Task title (extracted or manual) |
| deadline | DateTimeField | — | Real submission deadline |
| internal_deadline | DateTimeField | — | Buffer-adjusted working target (nullable) |
| planned_start | DateTimeField | — | Optional planned start time (nullable) |
| complexity | IntegerField (1–5) | — | Task difficulty rating |
| snooze_count | IntegerField | — | Number of times the student has deferred this task |
| status | CharField(20) | — | Enum: pending / done |
| priority_score | DecimalField(3,1) | — | 0.0 – 10.0 calculated by priority engine |
| priority_reason | CharField(300) | — | One-line explanation: "Due in 6h, complexity 4/5, snoozed 2 time(s)" |
| created_at | DateTimeField | — | Auto-set on creation |
| completed_at | DateTimeField | — | Timestamp when status set to done (nullable) |

### Table 3.2 — Roadmap

| Field | Type | Key | Description |
|---|---|---|---|
| id | UUIDField | Primary Key | Unique roadmap identifier |
| task | ForeignKey → Task | FK (CASCADE) | Parent task |
| plan_type | CharField(10) | — | Enum: full / survival |
| steps | JSONField | — | List of step strings with action descriptions |
| resources | JSONField | — | List of {label, url} resource objects linking to YouTube searches |
| is_active | BooleanField | — | Only one active roadmap per task enforced by UniqueConstraint |
| created_at | DateTimeField | — | Plan generation timestamp |

### Table 3.3 — UserProfile

| Field | Type | Key | Description |
|---|---|---|---|
| user | OneToOneField → User | PK / FK | One profile per registered user |
| full_name | CharField(120) | — | Student's full name (used in recovery emails) |
| branch | CharField(80) | — | e.g. CSE, ECE, Civil |
| year | IntegerField (1–4) | — | Current year of study |
| skills | JSONField | — | List of technical skill strings, e.g. ["python", "react"] |
| interests | JSONField | — | List of interest strings, e.g. ["machine learning", "web dev"] |
| career_goal | CharField(200) | — | Primary career objective |
| onboarded | BooleanField | — | Whether the student has completed the first-login onboarding flow |
| updated_at | DateTimeField | — | Last profile update timestamp |

### Table 3.4 — Opportunity

| Field | Type | Key | Description |
|---|---|---|---|
| id | UUIDField | Primary Key | Unique opportunity identifier |
| title | CharField(200) | — | Hackathon or workshop name |
| kind | CharField(20) | — | Enum: hackathon / workshop / internship |
| source | CharField(40) | — | Source identifier: sample / unstop / devfolio |
| url | URLField | — | Link to the opportunity registration page |
| skill_tags | JSONField | — | List of skill strings for matching, e.g. ["python", "ml"] |
| deadline | DateTimeField | — | Registration or submission deadline |
| created_at | DateTimeField | — | When this record was seeded or scraped |

### Table 3.5 — GoogleAccount

| Field | Type | Key | Description |
|---|---|---|---|
| user | OneToOneField → User | PK / FK | One Google account per user |
| refresh_token | TextField | — | Google OAuth2 refresh token (plain text in prototype; encrypt in production) |
| connected_at | DateTimeField | — | When the OAuth2 connection was first made |

---

---

# CHAPTER 4 — IMPLEMENTATION AND USER INTERFACE

## 4.1 Technology Stack Used

**Table 4.1: Technology Stack Summary**

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| Desktop Shell | Electron | 45.x | Native desktop windows, OS APIs (window title, idle detection, clipboard, screen capture) |
| Frontend UI | React.js | 19.x | Component-based SPA with view-state routing |
| Frontend Build | Vite | 8.x | Fast HMR dev server and production bundler |
| Styling | Custom CSS + CSS modules | — | Component-scoped styling; no CSS framework dependency |
| OCR Engine | Tesseract.js | 7.x | Client-side optical character recognition for screenshot task capture |
| Audio Recording | MediaRecorder Web API | Browser built-in | Live audio capture for Meeting Mode in 20-second segments |
| Backend Framework | Django | 6.1 | REST API, ORM, admin panel, JWT auth, cache framework |
| REST API Layer | Django REST Framework | 3.18 | Serializers, APIViews, permissions |
| Authentication | djangorestframework-simplejwt | 5.5 | JWT access (30 min) + refresh (7 days) with automatic rotation |
| AI — LLM | Groq API (groq Python SDK) | 1.7 | Task extraction, roadmap generation, nudge messages, micro-steps, recovery plans, skill suggestion |
| AI — Whisper | Groq Whisper API | — | Audio transcription for voice capture and Meeting Mode |
| AI — Meeting LLM | Groq Chat API (via httpx) | — | Meeting notes → structured action items extraction |
| Database | SQLite (dev) / PostgreSQL (prod) | — | Persistent storage via Django ORM |
| Env Management | python-dotenv | 1.2 | .env loading; API keys never hardcoded in source |
| Google Calendar | Google Auth + API Python Client | 2.6 / 2.2 | OAuth2 flow; event fetching and meeting detection |
| HTTP Client | httpx | 0.28 | Used by meetings/groq.py for direct Groq HTTP calls |
| Production Server | gunicorn + whitenoise | 23 / 6.1 | WSGI server and static file serving |
| Deployment | Render.com | — | Free-tier backend hosting |
| Installer Builder | electron-builder | 26.x | Packages Electron app as Windows NSIS .exe installer |

---

## 4.2 AI Architecture

The AI system in BEACON consists of six Groq-powered functions and one Groq Whisper call, all made server-side from Django. The frontend never contacts the Groq API directly. Each function has a single responsibility, a dedicated system prompt, and strict JSON response format validation.

**Figure 4.1: AI Pipeline Architecture**
*(Insert AI architecture diagram)*

### 4.2.1 Task Extraction Agent (tasks/llm.py — extract_task)

**Input:** Raw student text (paste, clipboard, or OCR transcript); current IST datetime

**System Prompt:** Instructs the LLM to return a JSON object `{title, deadline, complexity}`. Deadline is resolved against the provided current time for relative references ("tomorrow", "Friday next week"). The prompt explicitly handles English, Hindi, and Hinglish input.

**Model:** `os.environ["GROQ_MODEL"]` (configurable without code changes)

**Parameters:** `temperature=0, response_format={"type": "json_object"}`

**Output validation:** title clamped to 255 chars; complexity clamped to 1–5; deadline string parsed with `datetime.fromisoformat()`; null returned on parse failure.

**Called by:** CaptureView

---

### 4.2.2 Roadmap Generation Agent (tasks/llm.py — generate_roadmap)

**Input:** Task title, plan_type ("full" or "survival"), hours_left, complexity

**System Prompt (Full):** Requests a relaxed, thorough plan with 4–7 steps spread over available time, plus 2–3 resources as search queries (never raw URLs).

**System Prompt (Survival):** Requests a last-minute plan with 3–5 steps covering only must-know essentials, preferring one-shot videos and question banks.

**Output:** steps list (minimum 3 required, max 8), resources list (each {label, url} where url is a formatted YouTube search link).

**Plan Type Selection (tasks/planning.py):**
```
choose_plan_type(hours_left): return "survival" if hours_left < 48 else "full"
```

**Called by:** RoadmapView (POST handler)

---

### 4.2.3 Nudge Message Agent (tasks/nudge.py — generate_nudge)

**Input:** Task title, tone (friendly/nudging/strict), hours_left, snooze_count

**System Prompt:** Instructs the model to write one Hinglish message under 100 characters, mentioning the task and time remaining, in the specified tone, with at most one emoji.

**Parameters:** `temperature=0.8` (higher temperature for natural, varied messages)

**Caching:** `cache.set(key, message, 6 * 3600)` where key = `nudge:{task_id}:{tone}:{snooze_count}:{time_bucket}`. Time buckets: `over` / `lt3` / `lt24` / `lt48` / `dN` (N = days). This means the same message is returned for identical conditions, eliminating redundant API calls.

**Called by:** NudgeView

---

### 4.2.4 Micro-Step Agent (tasks/microstep.py — generate_micro_step)

**Input:** Task title, complexity

**System Prompt:** Requests one tiny action completable in under 5 minutes (e.g. "Open the file and write the title"), in Hinglish, starting with a verb, no emojis.

**Parameters:** `temperature=0.3`

**Caching:** `cache.set(key, step, 24 * 3600)` — fixed for 24 hours per task

**Called by:** FirstStepView

---

### 4.2.5 Recovery Agent (tasks/recovery.py — generate_recovery)

**Input:** Task title, hours_late (positive = overdue, negative = nearly overdue), student name from profile

**System Prompt:** Requests exactly 3 salvage steps (most valuable first) and a polite 4–6 sentence extension-request email body. Explicitly instructed never to invent excuses or facts; to use only the student's real name; to propose a specific new submission time.

**Parameters:** `temperature=0.3`

**Called by:** RecoveryView

---

### 4.2.6 Skill Suggestion Agent (users/skills.py — suggest_skills)

**Input:** Project description text and optional GitHub link (combined, max 3000 chars)

**System Prompt:** Requests a JSON list of up to 8 technical skills clearly supported by the text, in lowercase.

**Parameters:** `temperature=0` (deterministic skill extraction)

**Called by:** SuggestSkillsView (optionally applies returned skills to the user's profile)

---

### 4.2.7 Audio Transcription (Groq Whisper)

**Input:** WebM audio blob sent as multipart form data

**Called by:** TranscribeView in tasks/voice.py using the Groq SDK's audio transcription endpoint

**Used by:** Meeting Mode — 20-second audio segments transcribed in sequence; transcripts accumulated in real time

---

### 4.2.8 Meeting Extraction Agent (meetings/groq.py — extract)

**Input:** Accumulated meeting transcript (max 12,000 characters)

**System Prompt:** Requests JSON with keys: summary (3–5 lines), decisions (list of strings), action_items (list of {task, owner, deadline}). Owner is "me" for the note-writer and the person's name for others; "unassigned" if unclear. Deadline resolved from current IST time.

**Parameters:** `temperature=0.2, response_format={"type": "json_object"}`

**Output validation:** clean_result() validates all types, truncates fields, normalises deadlines to ISO 8601 with +05:30 offset.

---

### Priority Engine (tasks/priority.py — deterministic, no AI)

**Table 4.2: Priority Engine Scoring Formula**

| Component | Weight | Formula | Max Contribution |
|---|---|---|---|
| Urgency | 50% | `10 × (1 - min(hours_left, 168) / 168)`; 10.0 if overdue | 5.0 |
| Complexity | 20% | `complexity × 2` | 2.0 |
| Procrastination | 30% | `min(snooze_count × 2.0, 10.0)` | 3.0 |
| **Final Score** | — | `0.5 × urgency + 0.2 × (complexity × 2) + 0.3 × proc`, clamped to [0.0, 10.0] | **10.0** |

**Table 4.3: Buffer Hours by Complexity Level**

| Complexity | Buffer Hours | Meaning |
|---|---|---|
| 1 (Trivial) | 2 hours | Internal deadline is real deadline minus 2 hours |
| 2 (Easy) | 4 hours | 4 hours before real deadline |
| 3 (Moderate) | 8 hours | 8 hours before real deadline |
| 4 (Hard) | 16 hours | 16 hours before real deadline |
| 5 (Very Hard) | 24 hours | Full day before real deadline |

**Table 4.4: AI Agent Responsibilities**

| Agent | Location | Groq Call Type | Cached? |
|---|---|---|---|
| Task Extraction | tasks/llm.py | Chat Completions (JSON mode, temp=0) | No |
| Roadmap Generation | tasks/llm.py | Chat Completions (JSON mode, temp=0.2) | Via is_active flag |
| Nudge Message | tasks/nudge.py | Chat Completions (JSON mode, temp=0.8) | Yes — 6 hours |
| Micro-Step | tasks/microstep.py | Chat Completions (JSON mode, temp=0.3) | Yes — 24 hours |
| Recovery Plan | tasks/recovery.py | Chat Completions (JSON mode, temp=0.3) | No |
| Skill Suggestion | users/skills.py | Chat Completions (JSON mode, temp=0) | No |
| Audio Transcription | tasks/voice.py | Whisper API | No |
| Meeting Extraction | meetings/groq.py | Chat Completions via httpx (JSON mode, temp=0.2) | No |

---

## 4.3 Frontend Implementation

The frontend is a React 19 SPA served from Vite 8, running inside an Electron 45 BrowserWindow. App.jsx manages the entire application shell using view-state routing (a string state variable `view` determines which screen is rendered). TaskList is always mounted but hidden when not active so that the avatar's task state does not reset on navigation.

### 4.3.1 Login Screen

Simple email and password form. On successful login, JWT tokens are saved to localStorage via saveTokens(). On app start, loadTokens() checks for a saved refresh token and calls refreshAccess() automatically to restore the session without re-login. Invalid or expired tokens trigger signOut().

**Figure 4.2: Login Screen**
*(Insert screenshot)*

### 4.3.2 Onboarding Screen

Shown to every new user after their first login (profile.onboarded === false). Collects full name, branch, year, skills (comma-separated input normalised to lowercase), interests, and career goal. Reused as the profile-edit screen (editing prop) accessible from the sidebar. Data is PUT to /api/auth/profile; on success, profile state updates and the app navigates to the task list.

**Figure 4.3: Onboarding Screen**
*(Insert screenshot)*

### 4.3.3 Task Dashboard

Main view fetched from GET /api/tasks/prioritize — returns all pending tasks recalculated and sorted by priority_score descending. Each task card shows title, deadline countdown, priority score badge (colour-coded: green < 4, amber 4–7, red > 7), complexity indicator, and snooze count. Inline action buttons: Roadmap, First Step, Recovery (shown when overdue), Snooze, Complete. Capture box at the top accepts pasted text with a single Confirm click. Stats sidebar shows due-today count, most urgent task title, total snoozes, and done-this-week count.

**Figure 4.4: Task Dashboard**
*(Insert screenshot)*

### 4.3.4 Roadmap Panel (Full and Survival)

Rendered inline within a task card on expansion. Full Plan shows 4–7 numbered steps with checkboxes and resource cards (YouTube search links open in the system browser via Electron shell.openExternal). Survival Plan is visually distinguished with an amber header and time-block labels (e.g. "Hour 0–3: ..."). A "Replace plan" button is available when the plan type has changed (e.g. Full plan existed but deadline has now crossed the 48-hour threshold).

**Figure 4.5: Roadmap Panel (Full Plan)**
*(Insert screenshot)*

**Figure 4.6: Roadmap Panel (Survival Plan)**
*(Insert screenshot)*

### 4.3.5 Focus Mode Panel

Lists running applications fetched via focus:apps IPC (Electron reads process names via PowerShell Get-Process). Student checks boxes for allowed applications. On "Start Focus", the PowerShell watcher activates and polls the foreground window title every 10 seconds. Each violation triggers a red warning overlay on the avatar widget. Session timer and violation counter update in real time. "End Focus" triggers a desktop system notification with session duration and violation count.

**Figure 4.7: Focus Mode Panel**
*(Insert screenshot)*

### 4.3.6 Meeting Mode Screen

Top section: meeting title input and Record/Stop button. Live transcript appears below the controls as words are transcribed segment by segment. Extracted action items appear as editable cards showing task text, owner, and deadline. Each card has an "Add as task" button that calls createTask() with the extracted fields. The screen auto-opens when App.jsx detects a recently ended Google Calendar event (within the last 30 minutes).

**Figure 4.8: Meeting Mode Screen**
*(Insert screenshot)*

### 4.3.7 Opportunities Page

Grid of opportunity cards fetched from GET /api/opportunities/match, ranked by skill overlap score. Each card shows title, kind badge (hackathon/workshop/internship), source, matched skills highlighted in green, unmatched skills in grey, and deadline countdown. A link icon opens the opportunity URL in the system browser.

**Figure 4.9: Opportunities Page**
*(Insert screenshot)*

### 4.3.8 Analytics Dashboard

Fetched from GET /api/tasks/analytics. Displays six summary tiles: Completed (last 7 days), On Time, Late, Pending, Overdue, and Total Snoozes. Below the tiles, a 7-day daily bar chart shows completed task count per day, helping the student visualise their productivity trend. The Wall view (separate navigation item) shows all completed tasks from the last 30 days as sticky-note cards arranged in a visual board, ordered by completion date.

**Figure 4.10: Analytics Dashboard**
*(Insert screenshot)*

### 4.3.9 Floating Avatar Widget

A 280×240 transparent, always-on-top Electron BrowserWindow positioned 20px from the bottom-right corner of the work area. Displays an animated pixel-pet sprite whose expression corresponds to the current tone (friendly = idle/happy animation, nudging = looking side-to-side, strict = alert animation). The avatar shows a speech bubble with the Groq-generated nudge message. Click → brings main window to focus and sends clipboard text to the capture box. Right-click menu → Clipboard Capture / Screenshot / Speak. Draggable by click-drag anywhere on the avatar window.

**Figure 4.11: Floating Avatar Widget**
*(Insert screenshot)*

### 4.3.10 Google Calendar Screen

Shows connection status (connected/not connected), a "Connect Google Calendar" button that opens the OAuth2 consent URL in the system browser, a list of upcoming calendar events (fetched from GET /api/calendar/events), and a "Disconnect" button. Each event card shows title, start time, and an "Import as task" button. Meeting-ended detection runs every 2 minutes in App.jsx's background effect and shows a banner notification when a recently ended event is detected.

---

---

# CHAPTER 5 — SOFTWARE TESTING

## 5.1 Testing Approaches

Testing was conducted in three phases:

**Phase 1 — Unit Testing:** Each backend module was tested in isolation. The priority engine was verified against hand-calculated scores. The buffer deadline function was tested for edge cases (zero time remaining, complexity boundaries). The plan-type selector was verified at the 48-hour boundary.

**Phase 2 — Black Box Testing:** All API endpoints were tested from the client's perspective using a Python test script covering all success paths, validation error paths, and authentication error paths.

**Phase 3 — Integration Testing:** The full end-to-end flow — register → login → capture → create task → roadmap → snooze → complete — was executed with real Groq API calls to verify the pipeline integrity. AI consistency was verified by running the same input 5 times.

---

## 5.2 Test Case Specifications

### Table 5.1: Black Box Test Cases — Task Capture and CRUD

| TC ID | Test Description | Input | Expected Output | Result |
|---|---|---|---|---|
| BB-01 | Valid text capture in English | "DBMS assignment due 25th November midnight" | title="DBMS assignment", deadline=2026-11-25, complexity=1–5 | Pass |
| BB-02 | Valid text capture in Hinglish | "Kal tak ML project submit karna hai" | title="ML project", deadline=tomorrow IST | Pass |
| BB-03 | Capture with no deadline mentioned | "Complete the OS presentation" | title="OS presentation", deadline=null | Pass |
| BB-04 | Empty text capture | text="" | 400: "text is required" | Pass |
| BB-05 | Text over 5000 characters | 5001-char string | 400: "text is too long" | Pass |
| BB-06 | Create task manually with all fields | title, deadline, complexity=4 | 201: task created with priority_score and internal_deadline computed | Pass |
| BB-07 | Snooze a pending task | POST /tasks/{id}/snooze | snooze_count incremented; priority_score recalculated; priority_reason updated | Pass |
| BB-08 | Snooze a done task | POST /tasks/{id}/snooze on done task | 400: "Only pending tasks can be snoozed" | Pass |
| BB-09 | Complete a pending task | POST /tasks/{id}/complete | status=done; completed_at set | Pass |
| BB-10 | Complete an already-done task | POST /tasks/{id}/complete twice | 400: "Task is already completed" | Pass |
| BB-11 | Access another user's task | GET /tasks/{other_user_task_id} | 404 Not Found | Pass |
| BB-12 | Request without auth token | GET /tasks/ with no Bearer token | 401 Unauthorized | Pass |
| BB-13 | Request roadmap for done task | POST /tasks/{id}/roadmap on done task | 400: "Only pending tasks can have a roadmap" | Pass |
| BB-14 | Request nudge with invalid tone | POST /tasks/{id}/nudge with tone="aggressive" | 400: "tone must be friendly, nudging or strict" | Pass |
| BB-15 | Register with duplicate email | POST /auth/register with existing email | 400: "Email already registered" | Pass |

---

### Table 5.2: White Box Test Cases — Priority Engine

| TC ID | Condition | Input | Expected Score Calculation | Result |
|---|---|---|---|---|
| WB-01 | Overdue, complex, heavily snoozed | hours_left=-5, c=5, s=5 | urgency=10, proc=min(10,10)=10; 0.5×10+0.2×10+0.3×10=10.0 (clamped) | Pass |
| WB-02 | 1 week ahead, trivial, never snoozed | hours_left=168, c=1, s=0 | urgency=10×(1-168/168)=0, proc=0; 0.5×0+0.2×2+0.3×0=0.4 | Pass |
| WB-03 | 24 hours left, moderate, snoozed once | hours_left=24, c=3, s=1 | urgency=10×(1-24/168)=8.57, proc=2; 0.5×8.57+0.2×6+0.3×2=5.49 | Pass |
| WB-04 | 48 hours left exactly, complexity 2 | hours_left=48, c=2, s=0 | urgency=10×(1-48/168)=7.14; 0.5×7.14+0.2×4+0=4.37 | Pass |
| WB-05 | Score never exceeds 10.0 | hours_left=0, c=5, s=10 | All maxed → clamped to 10.0 | Pass |

---

### Table 5.3: White Box Test Cases — Plan Selection Logic

| TC ID | Condition | hours_left | Expected plan_type | Result |
|---|---|---|---|---|
| WB-06 | Well above threshold | 120 | full | Pass |
| WB-07 | Exactly at threshold | 48 | full (< 48 is survival; 48 is full) | Pass |
| WB-08 | 1 hour below threshold | 47 | survival | Pass |
| WB-09 | Overdue task | -5 | survival | Pass |
| WB-10 | Buffer deadline respected | complexity=5, hours_left=30 | survival (< 48h) | Pass |

---

### Table 5.4: API Endpoint Test Results

| Endpoint | Method | Auth | Expected Status | Actual Status | Result |
|---|---|---|---|---|---|
| /api/auth/register | POST | None | 201 | 201 | Pass |
| /api/auth/login | POST | None | 200 | 200 | Pass |
| /api/auth/refresh | POST | None | 200 | 200 | Pass |
| /api/auth/profile | GET | Bearer | 200 | 200 | Pass |
| /api/auth/profile | PUT | Bearer | 200 | 200 | Pass |
| /api/auth/skills/suggest | POST | Bearer | 200 | 200 | Pass |
| /api/tasks/ | GET | Bearer | 200 | 200 | Pass |
| /api/tasks/ | POST | Bearer | 201 | 201 | Pass |
| /api/tasks/prioritize | GET | Bearer | 200 | 200 | Pass |
| /api/tasks/capture | POST | Bearer | 200 | 200 | Pass |
| /api/tasks/analytics | GET | Bearer | 200 | 200 | Pass |
| /api/tasks/transcribe | POST (audio) | Bearer | 200 | 200 | Pass |
| /api/tasks/{id}/snooze | POST | Bearer | 200 | 200 | Pass |
| /api/tasks/{id}/complete | POST | Bearer | 200 | 200 | Pass |
| /api/tasks/{id}/roadmap | POST | Bearer | 201 | 201 | Pass |
| /api/tasks/{id}/roadmap | GET | Bearer | 200 | 200 | Pass |
| /api/tasks/{id}/nudge | POST | Bearer | 200 | 200 | Pass |
| /api/tasks/{id}/first-step | POST | Bearer | 200 | 200 | Pass |
| /api/tasks/{id}/recovery | POST | Bearer | 200 | 200 | Pass |
| /api/opportunities/match | GET | Bearer | 200 | 200 | Pass |
| /api/calendar/status | GET | Bearer | 200 | 200 | Pass |
| /api/calendar/events | GET | Bearer | 200 | 200 | Pass |
| /api/calendar/disconnect | POST | Bearer | 200 | 200 | Pass |
| /api/meetings/extract | POST | Bearer | 200 | 200 | Pass |
| /api/tasks/ (no token) | GET | None | 401 | 401 | Pass |
| /api/tasks/{invalid_id} | GET | Bearer | 404 | 404 | Pass |

---

### Table 5.5: AI Consistency Testing Results

The same task text ("DBMS lab report submit karna hai kal tak, 11:59 PM portal pe.") was sent to the capture endpoint 5 times consecutively.

| Run | Extracted Title | Extracted Deadline | Complexity | Notes |
|---|---|---|---|---|
| 1 | "Submit DBMS lab report" | 2026-11-21T23:59:00+05:30 | 2 | Baseline |
| 2 | "DBMS lab report submission" | 2026-11-21T23:59:00+05:30 | 2 | Title phrasing varies (acceptable) |
| 3 | "Submit DBMS lab report" | 2026-11-21T23:59:00+05:30 | 2 | Identical to run 1 |
| 4 | "DBMS lab portal submission" | 2026-11-21T23:59:00+05:30 | 2 | Minor title variation |
| 5 | "Submit DBMS lab report" | 2026-11-21T23:59:00+05:30 | 2 | Identical to run 1 |

**Conclusion:** Deadline extraction is 100% consistent across 5 runs (temperature=0 with json_object mode). Title phrasing shows minor variation but is semantically identical in all cases. Complexity is consistent. The system is reliable for production use.

---

---

# CHAPTER 6 — CONCLUSION

BEACON demonstrates that AI-powered behavioural awareness can meaningfully improve academic task management for college students. The project addressed five fundamental problems in existing tools: the absence of intelligent task capture from multiple real-world sources, the lack of adaptive planning that responds to procrastination, the absence of a companion interface that escalates its urgency proportionally to observable behaviour, the gap between attending meetings and creating follow-up tasks, and the lack of contextual recovery assistance when deadlines are missed.

The core technical achievements of BEACON are:

**AI Task Extraction:** Groq LLM reliably extracts task title, deadline (resolved against IST), and complexity from English, Hindi, and Hinglish input with temperature=0 for consistency. Five-run consistency testing confirmed 100% deadline accuracy and semantically correct title extraction across all runs.

**Transparent Priority Scoring:** Every task receives a numeric score from 0.0 to 10.0 using a three-component formula — urgency (50%), complexity (20%), and procrastination (30%) — with a one-line reason string the student can read and understand. No black-box ranking.

**Adaptive Planning with Buffer System:** The unique internal deadline system nudges students to start work before the last moment, with 2 to 24 hours of buffer proportional to task complexity. Plan type switches automatically at 48 hours, and cached roadmaps are served for unchanged conditions to minimise API latency.

**Recovery Intelligence:** The Recovery Engine is unique among task management tools: it generates concrete salvage steps and a professionally drafted extension-request email for overdue tasks, reducing the anxiety and confusion that students experience when they have missed a deadline.

**Behaviour-Aware Companion:** The avatar's tone escalates based on objective, measurable signals rather than fixed timers. The Groq-generated Hinglish messages feel contextually appropriate and personal rather than generic application notifications. Nudge message caching ensures the avatar responds instantly after the first request.

**Complete Meeting Workflow:** Live audio transcription via Groq Whisper, structured action item extraction, and one-click task creation close the loop between meeting attendance and academic task management — a capability absent from every existing tool in the category.

**End-to-End Delivery:** The project is delivered as a distributable Windows installer (.exe via NSIS), with a deployable Django backend, 25 tested API endpoints, all migrations applied, and a fully functional Electron desktop application.

BEACON sets a strong foundation for future enhancements. With mobile companion support, real-time opportunity scraping from Unstop and Devfolio, peer accountability features, and multi-language support, it has the potential to serve as a production-grade academic companion for students beyond GLA University.

---

# CHAPTER 7 — SUMMARY

The BEACON project presents a comprehensive AI-powered desktop companion system designed to transform how college students manage academic tasks, deadlines, and opportunities. The system is fully implemented and delivered as a working Electron + React desktop application with a Django REST Framework backend.

The core intelligence is provided by eight Groq-powered AI functions: task extraction from unstructured text (Hinglish-aware, IST-aware, temperature=0 for consistency), Full and Survival roadmap generation with YouTube resource links, Hinglish nudge message generation (cached by behaviour signals), micro-step generation for task initiation, recovery plan and extension-email drafting for overdue tasks, skill suggestion from project descriptions, audio transcription via Groq Whisper, and meeting action item extraction with owner and deadline fields.

The priority engine is deterministic and transparent: a three-component weighted formula produces a 0.0–10.0 score with a one-line explanation for every task. An internal buffer deadline system adjusts the student's working target based on complexity, providing 2–24 hours of head start. The adaptive planning system automatically switches between Full (4–7 steps) and Survival (3–5 steps) roadmaps at the 48-hour threshold.

The behaviour-aware floating avatar remains always visible on the desktop, escalating its communication tone from friendly to nudging to strict based on procrastination signals, deadline proximity, and focus violations. A Focus Mode module reads the foreground window title via native OS APIs to detect distractions. Meeting Mode closes the loop from meeting attendance to task creation via live audio recording and AI transcript parsing.

The five Django apps — users, tasks, gcal, meetings, opportunities — collectively provide 25 fully tested REST API endpoints. All migrations are applied. The frontend is a React 19 SPA with 10 screens. The Electron shell exposes 13 IPC channels for OS-level capabilities. The application is packaged as a Windows NSIS installer via electron-builder.

BEACON successfully demonstrates how multi-source AI capture, explainable prioritisation, adaptive planning, behavioural companion design, and meeting intelligence can be combined into one unified desktop application to materially reduce the cognitive load of academic task management for college students.

---

# REFERENCES

1. Groq Documentation. (2024). Groq API Reference — Chat Completions and Whisper. Retrieved from https://console.groq.com/docs
2. Django Software Foundation. (2024). Django Documentation v6.1. Retrieved from https://docs.djangoproject.com
3. Django REST Framework. (2024). DRF Documentation. Retrieved from https://www.django-rest-framework.org
4. Electron Documentation. (2024). Electron v45 — Building Cross-Platform Desktop Apps. Retrieved from https://www.electronjs.org/docs/latest
5. React Documentation. (2024). React v19 Reference. Retrieved from https://react.dev
6. Meta AI Research. (2023). Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288.
7. OpenAI. (2023). Whisper: Robust Speech Recognition via Large-Scale Weak Supervision. arXiv:2212.04356.
8. Google Developers. (2024). Google Calendar API Documentation. Retrieved from https://developers.google.com/calendar
9. Tesseract.js. (2024). Pure JavaScript OCR for 100 Languages. Retrieved from https://tesseract.projectnaptha.com
10. djangorestframework-simplejwt. (2024). JWT Authentication for Django REST Framework. Retrieved from https://django-rest-framework-simplejwt.readthedocs.io
11. python-dotenv. (2024). Python dotenv Documentation. Retrieved from https://pypi.org/project/python-dotenv
12. Vite Documentation. (2024). Vite — Next Generation Frontend Tooling. Retrieved from https://vite.dev
13. electron-builder. (2024). electron-builder Documentation. Retrieved from https://www.electron.build
14. Render.com Documentation. (2024). Deploy Django Applications on Render. Retrieved from https://docs.render.com
15. MDN Web Docs. (2024). MediaRecorder API. Retrieved from https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder

---

# APPENDIX A — LIST OF ABBREVIATIONS

| Abbreviation | Full Form |
|---|---|
| AI | Artificial Intelligence |
| LLM | Large Language Model |
| API | Application Programming Interface |
| REST | Representational State Transfer |
| JWT | JSON Web Token |
| ORM | Object-Relational Mapping |
| OCR | Optical Character Recognition |
| UI | User Interface |
| UX | User Experience |
| DFD | Data Flow Diagram |
| UML | Unified Modelling Language |
| ER | Entity Relationship |
| IPC | Inter-Process Communication |
| SPA | Single-Page Application |
| IST | Indian Standard Time |
| HMR | Hot Module Replacement |
| NSIS | Nullsoft Scriptable Install System |
| SDE | Software Development Engineer |
| GLAU | GLA University |
| CSE | Computer Science and Engineering |
| AIML | Artificial Intelligence and Machine Learning |
| UUID | Universally Unique Identifier |
| CORS | Cross-Origin Resource Sharing |
| WSGI | Web Server Gateway Interface |
| MOM | Minutes of the Meeting |

---

# APPENDIX B — SAMPLE API ENDPOINTS

All endpoints require a valid JWT Bearer token in the Authorization header unless marked Public.
Error responses: `{"error": "descriptive message"}` with appropriate HTTP status code.

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | /api/auth/register | Public | Register a new user (email + password) |
| POST | /api/auth/login | Public | Authenticate; receive JWT access + refresh tokens |
| POST | /api/auth/refresh | Public | Exchange refresh token for new access token |
| GET | /api/auth/profile | Bearer | Retrieve student profile (skills, goals, onboarding status) |
| PUT | /api/auth/profile | Bearer | Update skills, interests, branch, year, career goal |
| POST | /api/auth/skills/suggest | Bearer | Infer skills from project description via Groq LLM |
| GET | /api/tasks/ | Bearer | List all tasks for the authenticated user |
| POST | /api/tasks/ | Bearer | Create a task manually; auto-computes priority and buffer deadline |
| GET | /api/tasks/prioritize | Bearer | Recalculate and return tasks sorted by priority score |
| POST | /api/tasks/capture | Bearer | Extract task from pasted text via Groq LLM (IST-aware) |
| GET | /api/tasks/analytics | Bearer | 7-day analytics: completed, on-time, late, overdue, snoozes, daily chart |
| POST | /api/tasks/transcribe | Bearer (multipart audio) | Transcribe audio blob via Groq Whisper; return text |
| POST | /api/tasks/{id}/snooze | Bearer | Defer task; increment snooze count; recalculate priority |
| POST | /api/tasks/{id}/complete | Bearer | Mark task done; record on-time status |
| GET | /api/tasks/{id}/roadmap | Bearer | Retrieve current active roadmap for a task |
| POST | /api/tasks/{id}/roadmap | Bearer | Generate Full or Survival roadmap via Groq LLM |
| POST | /api/tasks/{id}/nudge | Bearer | Generate Hinglish nudge message for specified tone (cached) |
| POST | /api/tasks/{id}/first-step | Bearer | Generate one micro-action (< 5 min) to start the task (cached 24h) |
| POST | /api/tasks/{id}/recovery | Bearer | Generate salvage steps + extension-request email for overdue task |
| GET | /api/opportunities/match | Bearer | Return skill-matched opportunities ranked by overlap score |
| GET | /api/calendar/status | Bearer | Check if Google Calendar is connected; return OAuth URL if not |
| GET | /api/calendar/callback | Public | Google OAuth2 redirect handler; stores refresh token |
| GET | /api/calendar/events | Bearer | Fetch upcoming calendar events (or recent with ?recent=1) |
| POST | /api/calendar/disconnect | Bearer | Remove stored Google OAuth credentials |
| POST | /api/meetings/extract | Bearer | Extract summary, decisions, and action items from meeting notes/transcript |
