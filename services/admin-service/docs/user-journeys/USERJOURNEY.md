# Admin User Journeys

This document outlines the key user journeys for administrators using the Admin Service.

---

## Journey 1: Admin Reviewing User Activity

### Overview
An administrator needs to investigate a user's activity on the platform, either for support purposes or to review reported behavior.

### Actors
- **Admin**: Platform administrator with `admin` role

### Preconditions
- Admin is authenticated with valid Firebase credentials
- Admin has `admin` role assigned
- Target user exists in the system

### Steps

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     ADMIN REVIEWING USER ACTIVITY                           │
└─────────────────────────────────────────────────────────────────────────────┘

1. LOGIN & AUTHENTICATION
   ┌──────────┐     ┌──────────────┐     ┌──────────────┐
   │  Admin   │────>│ Admin Portal │────>│ Firebase Auth│
   │  Login   │     │   (Login)    │     │  (Verify)    │
   └──────────┘     └──────────────┘     └──────────────┘
                            │                    │
                            │<───────────────────┘
                            │   (Token + Admin Role)
                            ▼
                    ┌──────────────┐
                    │  Dashboard   │
                    │   Landing    │
                    └──────────────┘

2. SEARCH FOR USER
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │   Navigate   │────>│ Enter Search │────>│ GET /admin/  │
   │  to Users    │     │   Criteria   │     │    users     │
   └──────────────┘     └──────────────┘     └──────────────┘
                                                    │
                        Search Options:             │
                        - Email address             │
                        - User name                 │
                        - User ID                   ▼
                                            ┌──────────────┐
                                            │ User Results │
                                            │    List      │
                                            └──────────────┘

3. VIEW USER DETAILS
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │ Select User  │────>│ GET /admin/  │────>│  User Detail │
   │  from List   │     │ users/{id}   │     │     View     │
   └──────────────┘     └──────────────┘     └──────────────┘
                                                    │
                        Information Displayed:      │
                        - Profile data              │
                        - Account status            │
                        - Activity summary          │
                        - Internal notes            ▼
                                            ┌──────────────┐
                                            │   Activity   │
                                            │   History    │
                                            └──────────────┘

4. REVIEW ACTIVITY HISTORY
   ┌──────────────┐     ┌──────────────┐
   │   View AI    │     │    View      │
   │ Interactions │     │  Workouts    │
   └──────────────┘     └──────────────┘
          │                    │
          └────────┬───────────┘
                   ▼
           ┌──────────────┐
           │  Activity    │
           │   Timeline   │
           └──────────────┘

5. TAKE ACTION (if needed)
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │  Add Note    │     │  Update      │     │  Contact     │
   │  to Profile  │     │   Status     │     │    User      │
   └──────────────┘     └──────────────┘     └──────────────┘
                               │
                               ▼
                        ┌──────────────┐
                        │ PUT /admin/  │
                        │ users/{id}   │
                        └──────────────┘
                               │
                               ▼
                        ┌──────────────┐
                        │ Audit Log    │
                        │  Created     │
                        └──────────────┘
```

### API Calls Made
1. `GET /admin/users?search={email}` - Search for user
2. `GET /admin/users/{id}` - Get detailed user information
3. `PUT /admin/users/{id}` - Update user status if needed

### Postconditions
- Admin has reviewed user activity
- Any status changes are logged in audit trail
- Notes added to user profile for future reference

### Error Scenarios
| Error | Response | Resolution |
|-------|----------|------------|
| User not found | 404 Not Found | Verify search criteria |
| Session expired | 401 Unauthorized | Re-authenticate |
| Insufficient permissions | 403 Forbidden | Contact super_admin |

---

## Journey 2: Updating AI Prompts

### Overview
An administrator needs to update an AI prompt to improve response quality or adjust behavior based on user feedback.

### Actors
- **Admin**: Platform administrator with `admin` role

### Preconditions
- Admin is authenticated with valid Firebase credentials
- Admin has `admin` role assigned
- Target prompt exists or admin wants to create new prompt

### Steps

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        UPDATING AI PROMPTS                                  │
└─────────────────────────────────────────────────────────────────────────────┘

1. NAVIGATE TO PROMPT MANAGEMENT
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │  Dashboard   │────>│  AI Config   │────>│   Prompts    │
   │              │     │    Menu      │     │    List      │
   └──────────────┘     └──────────────┘     └──────────────┘
                                                    │
                                                    ▼
                                            ┌──────────────┐
                                            │ GET /admin/  │
                                            │  ai/prompts  │
                                            └──────────────┘

2. SELECT PROMPT TO EDIT
   ┌──────────────────────────────────────────────────────────┐
   │                    PROMPT LIST                            │
   ├──────────────────────────────────────────────────────────┤
   │  Name              │ Category   │ Status │ Version       │
   ├───────────────────┼────────────┼────────┼───────────────┤
   │  workout_plan     │ workout    │ active │ v3            │
   │  nutrition_advice │ nutrition  │ active │ v2            │
   │  motivation_daily │ motivation │ draft  │ v1            │
   │  [+ New Prompt]   │            │        │               │
   └──────────────────────────────────────────────────────────┘
                               │
                               ▼
                        ┌──────────────┐
                        │ Select       │
                        │ workout_plan │
                        └──────────────┘

3. EDIT PROMPT CONTENT
   ┌─────────────────────────────────────────────────────────────────────────┐
   │                       PROMPT EDITOR                                      │
   ├─────────────────────────────────────────────────────────────────────────┤
   │  Name: workout_plan                                                      │
   │  Category: [workout ▼]                                                   │
   │  Status: [active ▼]                                                      │
   │                                                                          │
   │  ┌─────────────────────────────────────────────────────────────────┐    │
   │  │ You are a fitness coach creating a personalized workout plan.   │    │
   │  │                                                                  │    │
   │  │ User Profile:                                                    │    │
   │  │ - Fitness Level: {{fitness_level}}                              │    │
   │  │ - Goals: {{goals}}                                              │    │
   │  │ - Available Equipment: {{equipment}}                            │    │
   │  │                                                                  │    │
   │  │ Create a workout plan that is safe, effective, and motivating. │    │
   │  └─────────────────────────────────────────────────────────────────┘    │
   │                                                                          │
   │  Variables:                                                              │
   │  ┌──────────────────┬─────────────────────┬───────────────────┐         │
   │  │ Name             │ Description         │ Default           │         │
   │  ├──────────────────┼─────────────────────┼───────────────────┤         │
   │  │ fitness_level    │ User's fitness lvl  │ intermediate      │         │
   │  │ goals            │ User's goals        │ general fitness   │         │
   │  │ equipment        │ Available equipment │ none              │         │
   │  └──────────────────┴─────────────────────┴───────────────────┘         │
   │                                                                          │
   │  [Test Prompt]  [Save as Draft]  [Save & Activate]  [Cancel]            │
   └─────────────────────────────────────────────────────────────────────────┘

4. TEST PROMPT (Optional but Recommended)
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │ Click Test   │────>│ Enter Sample │────>│ View AI      │
   │   Prompt     │     │   Variables  │     │  Response    │
   └──────────────┘     └──────────────┘     └──────────────┘
                                                    │
                        Test Input:                 │
                        - fitness_level: beginner   │
                        - goals: weight loss        │
                        - equipment: dumbbells      ▼
                                            ┌──────────────┐
                                            │  Preview     │
                                            │   Output     │
                                            └──────────────┘

5. SAVE PROMPT
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │ Click Save   │────>│ PUT /admin/  │────>│   Prompt     │
   │ & Activate   │     │ai/prompts/{id}│    │   Updated    │
   └──────────────┘     └──────────────┘     └──────────────┘
                                                    │
                                                    ▼
                        ┌─────────────────────────────────────┐
                        │         VERSION HISTORY              │
                        ├─────────────────────────────────────┤
                        │ v4 (current) - 2024-01-15 14:30     │
                        │ v3           - 2024-01-10 09:15     │
                        │ v2           - 2024-01-05 11:00     │
                        │ v1           - 2024-01-01 08:00     │
                        └─────────────────────────────────────┘
                                                    │
                                                    ▼
                                            ┌──────────────┐
                                            │ Audit Log    │
                                            │  Created     │
                                            └──────────────┘
```

### API Calls Made
1. `GET /admin/ai/prompts` - List all prompts
2. `GET /admin/ai/prompts?category=workout` - Filter by category (optional)
3. `PUT /admin/ai/prompts/{id}` - Update prompt content

### Postconditions
- Prompt is updated and new version is created
- Previous version is preserved in history
- Change is logged in audit trail
- If activated, new prompt is immediately used by AI service

### Rollback Procedure
If issues arise with the new prompt:
1. Navigate to prompt version history
2. Select previous version
3. Click "Restore this version"
4. Confirm restoration

---

## Journey 3: Uploading Knowledge Base Document

### Overview
An administrator needs to upload a new document to the knowledge base to enhance the AI's knowledge and improve response accuracy.

### Actors
- **Admin**: Platform administrator with `admin` role

### Preconditions
- Admin is authenticated with valid Firebase credentials
- Admin has `admin` role assigned
- Document is prepared in supported format (PDF, TXT, MD)
- Document is within size limits (max 10MB)

### Steps

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                  UPLOADING KNOWLEDGE BASE DOCUMENT                          │
└─────────────────────────────────────────────────────────────────────────────┘

1. NAVIGATE TO KNOWLEDGE BASE
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │  Dashboard   │────>│   Content    │────>│  Knowledge   │
   │              │     │    Menu      │     │     Base     │
   └──────────────┘     └──────────────┘     └──────────────┘
                                                    │
                                                    ▼
                                            ┌──────────────┐
                                            │ GET /admin/  │
                                            │  knowledge   │
                                            └──────────────┘

2. VIEW EXISTING DOCUMENTS
   ┌───────────────────────────────────────────────────────────────────────────┐
   │                        KNOWLEDGE BASE                                      │
   ├───────────────────────────────────────────────────────────────────────────┤
   │  [+ Upload Document]    Filter: [All Categories ▼]    Search: [______]    │
   ├───────────────────────────────────────────────────────────────────────────┤
   │  Title                  │ Category   │ Status     │ Updated              │
   ├─────────────────────────┼────────────┼────────────┼──────────────────────┤
   │  Exercise Safety Guide  │ exercise   │ active     │ 2024-01-10           │
   │  Nutrition Basics       │ nutrition  │ active     │ 2024-01-08           │
   │  FAQ Document           │ faq        │ active     │ 2024-01-05           │
   │  Terms of Service       │ policy     │ processing │ 2024-01-15           │
   └───────────────────────────────────────────────────────────────────────────┘

3. INITIATE UPLOAD
   ┌──────────────┐
   │ Click Upload │
   │   Document   │
   └──────────────┘
          │
          ▼
   ┌─────────────────────────────────────────────────────────────────────────┐
   │                      UPLOAD DOCUMENT                                     │
   ├─────────────────────────────────────────────────────────────────────────┤
   │                                                                          │
   │  ┌─────────────────────────────────────────────────────────────────┐    │
   │  │                                                                  │    │
   │  │     ╔═══════════════════════════════════════╗                   │    │
   │  │     ║                                       ║                   │    │
   │  │     ║   Drag and drop file here            ║                   │    │
   │  │     ║   or click to browse                 ║                   │    │
   │  │     ║                                       ║                   │    │
   │  │     ║   Supported: PDF, TXT, MD            ║                   │    │
   │  │     ║   Max size: 10MB                     ║                   │    │
   │  │     ║                                       ║                   │    │
   │  │     ╚═══════════════════════════════════════╝                   │    │
   │  │                                                                  │    │
   │  └─────────────────────────────────────────────────────────────────┘    │
   │                                                                          │
   │  Title*: [_________________________________]                             │
   │                                                                          │
   │  Category*: [Select Category ▼]                                          │
   │             - exercise                                                   │
   │             - nutrition                                                  │
   │             - wellness                                                   │
   │             - faq                                                        │
   │             - policy                                                     │
   │                                                                          │
   │  Description: [____________________________________]                     │
   │               [____________________________________]                     │
   │                                                                          │
   │  Tags: [strength] [beginner] [safety] [+ Add Tag]                       │
   │                                                                          │
   │  [Cancel]                                              [Upload]          │
   └─────────────────────────────────────────────────────────────────────────┘

4. SELECT AND FILL DETAILS
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │ Select File  │────>│ Fill Title,  │────>│   Validate   │
   │              │     │ Category etc │     │    Input     │
   └──────────────┘     └──────────────┘     └──────────────┘
                                                    │
          Example:                                  │
          File: strength_training_guide.pdf         │
          Title: Strength Training Guide            │
          Category: exercise                        │
          Tags: strength, weights, progressive      ▼
                                            ┌──────────────┐
                                            │   Ready to   │
                                            │    Upload    │
                                            └──────────────┘

5. UPLOAD DOCUMENT
   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
   │ Click Upload │────>│ POST /admin/ │────>│  Processing  │
   │              │     │  knowledge   │     │    State     │
   └──────────────┘     └──────────────┘     └──────────────┘
                               │                    │
                               │                    │
          Request:             │                    │
          - multipart/form     │                    │
          - file binary        │                    │
          - metadata           ▼                    ▼
                        ┌──────────────────────────────────┐
                        │      UPLOAD PROGRESS              │
                        ├──────────────────────────────────┤
                        │  ████████████░░░░░░░░  60%       │
                        │                                   │
                        │  Uploading file...                │
                        └──────────────────────────────────┘

6. DOCUMENT PROCESSING
   ┌──────────────────────────────────────────────────────────┐
   │                  PROCESSING STATUS                        │
   ├──────────────────────────────────────────────────────────┤
   │                                                           │
   │  ✓ File uploaded successfully                            │
   │  ✓ Metadata saved                                        │
   │  ⟳ Extracting text content...                            │
   │  ○ Generating embeddings                                  │
   │  ○ Indexing for search                                    │
   │                                                           │
   │  Estimated time remaining: 2 minutes                      │
   │                                                           │
   └──────────────────────────────────────────────────────────┘
                               │
                               │ (Processing happens async)
                               ▼
   ┌──────────────────────────────────────────────────────────┐
   │                  PROCESSING COMPLETE                      │
   ├──────────────────────────────────────────────────────────┤
   │                                                           │
   │  ✓ File uploaded successfully                            │
   │  ✓ Metadata saved                                        │
   │  ✓ Text extracted (15,234 characters)                    │
   │  ✓ Embeddings generated (12 chunks)                      │
   │  ✓ Document indexed and searchable                       │
   │                                                           │
   │  Document is now ACTIVE and available for AI queries     │
   │                                                           │
   │  [View Document]                              [Close]     │
   └──────────────────────────────────────────────────────────┘

7. VERIFY DOCUMENT
   ┌──────────────┐     ┌──────────────┐
   │ View in      │────>│   Document   │
   │  List        │     │   Details    │
   └──────────────┘     └──────────────┘
                               │
   ┌───────────────────────────┴───────────────────────────────┐
   │                    DOCUMENT DETAILS                        │
   ├───────────────────────────────────────────────────────────┤
   │  Title: Strength Training Guide                            │
   │  ID: doc_abc123xyz                                         │
   │  Category: exercise                                        │
   │  Status: active                                            │
   │  File: strength_training_guide.pdf (2.4 MB)               │
   │  Uploaded: 2024-01-15 14:30:00 by admin@example.com       │
   │                                                            │
   │  Description:                                              │
   │  Comprehensive guide to strength training for all levels   │
   │                                                            │
   │  Tags: strength, weights, progressive                      │
   │                                                            │
   │  Processing Info:                                          │
   │  - Text chunks: 12                                         │
   │  - Total characters: 15,234                                │
   │  - Indexing complete: Yes                                  │
   │                                                            │
   │  [Edit] [Deactivate] [Delete] [Download]                  │
   └───────────────────────────────────────────────────────────┘
```

### API Calls Made
1. `GET /admin/knowledge` - List existing documents
2. `POST /admin/knowledge` - Upload new document (multipart/form-data)
3. `GET /admin/knowledge/{id}` - Verify document status (optional)

### Postconditions
- Document is uploaded and stored securely
- Document is processed and indexed for AI retrieval
- Document appears in knowledge base list
- Upload is logged in audit trail

### Error Scenarios
| Error | Response | Resolution |
|-------|----------|------------|
| File too large | 413 Payload Too Large | Reduce file size or split document |
| Unsupported format | 400 Bad Request | Convert to PDF, TXT, or MD |
| Processing failed | 500 Internal Error | Retry upload or contact support |
| Duplicate title | 400 Bad Request | Use unique title |

### Document Processing Pipeline
```
┌──────────┐    ┌───────────┐    ┌────────────┐    ┌──────────┐
│  Upload  │───>│  Extract  │───>│  Generate  │───>│  Index   │
│   File   │    │   Text    │    │ Embeddings │    │  Store   │
└──────────┘    └───────────┘    └────────────┘    └──────────┘
     │               │                  │               │
     ▼               ▼                  ▼               ▼
  Storage       PDF/TXT/MD          Vector           PostgreSQL
  (Cloud)       Parser             Model            + Search
```

---

## Summary

| Journey | Primary Actions | Key Endpoints |
|---------|-----------------|---------------|
| User Activity Review | Search, View, Update | GET/PUT /admin/users |
| AI Prompt Update | List, Edit, Test, Save | GET/PUT /admin/ai/prompts |
| Knowledge Upload | Upload, Process, Verify | POST /admin/knowledge |

All journeys:
- Require admin authentication
- Generate audit log entries
- Support error recovery
- Include validation at each step
