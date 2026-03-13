# AI Transcript UI Components

## Status
Completed

## Description
Add UI components to the web interface for AI-powered transcript analysis and chat:
1. **Analyze Button** - One-click analysis of the current transcript
2. **Chat Panel** - Always-visible side panel for chatting with AI about the transcript

## Dependencies
- Feature 6: Transcript Storage (stores segments for retrieval)
- Feature 7: AI Transcript Analysis & Chat (backend API)

## UI Components

### 1. Analyze Button
A button in the AI Chat panel header that triggers transcript analysis.

**Location**: AI Chat panel header (right side)

**Behavior**:
- Click → Call `POST /transcripts/{contact_id}/analyze`
- Show typing indicator while processing
- Display results as a card in the chat panel

**Analysis Result Card (in chat)**:
```
┌─────────────────────────────────────────────┐
│ 📊 Transcript Analysis                      │
├─────────────────────────────────────────────┤
│ SUMMARY                                     │
│ Customer called about a billing issue...   │
│                                             │
│ SENTIMENT                                   │
│ [Neutral]                                   │
│                                             │
│ KEY TOPICS                                  │
│ [Billing] [Refund] [Account]               │
│                                             │
│ ACTION ITEMS                                │
│ ☐ Process refund within 3-5 days           │
│ ☐ Send confirmation email                  │
│                                             │
│ SATISFACTION SCORE                          │
│ 7.5/10 ████████░░                          │
└─────────────────────────────────────────────┘
```

### 2. Chat Panel
A permanently visible side panel for interactive Q&A about the transcript.

**Location**: Right side of transcript container (always visible)

**Layout**:
```
┌─────────────────────────────────────────────────────────────────┐
│ Real-time Transcript                              [Logout]      │
├─────────────────────────────────────────────────────────────────┤
│ Live Caption                                                    │
├───────────────────────────────────────┬─────────────────────────┤
│                                       │ 🤖 AI Assistant [Analyze]│
│ Transcript entries...                 │ ───────────────────────│
│                                       │ Ask questions about    │
│ CUSTOMER: Hello, I need help...       │ the current transcript │
│                                       │                         │
│ YOU: Hi there, let me help...         │ 👤 What was the        │
│                                       │    customer's issue?   │
│ CUSTOMER: I have a billing...         │                         │
│                                       │ 🤖 The customer called │
│                                       │    about a billing     │
│                                       │    discrepancy...      │
│                                       │                         │
│                                       │ ───────────────────────│
│                                       │ [Type a message...] [→]│
└───────────────────────────────────────┴─────────────────────────┘
```

## UI States

### Analyze Button States
| State | Appearance | Behavior |
|-------|------------|----------|
| Default | `[📊 Analyze]` | Clickable |
| Loading | `[⏳ Analyzing...]` | Disabled, spinner |
| No Data | `[📊 Analyze]` (grayed) | Disabled, tooltip: "No transcript data" |
| Error | `[📊 Analyze]` | Show error toast |

### Chat Panel States
| State | Appearance |
|-------|------------|
| Default | Full panel always visible |
| Loading | Typing indicator `🤖 ...` |
| Error | Error message in chat |

## API Integration

### Analyze Button
```javascript
async function analyzeTranscript() {
    const response = await fetch(`/transcripts/${contactId}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    });
    const analysis = await response.json();
    showAnalysisModal(analysis);
}
```

### Chat Panel
```javascript
async function sendChatMessage(message) {
    const response = await fetch(`/transcripts/${contactId}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
            message,
            conversation_id: currentConversationId 
        })
    });
    const result = await response.json();
    currentConversationId = result.conversation_id;
    appendChatMessage('assistant', result.response);
}
```

## Styling

### Color Scheme (matching existing design)
```css
/* Analyze button */
.analyze-btn {
    background: #10b981;  /* Green accent */
    color: white;
}

/* Chat panel */
.chat-panel {
    background: #fafafa;
    border-left: 1px solid #e0e0e0;
    width: 380px;
}

/* User message */
.chat-message.user {
    background: #e3f2fd;
    border-left: 3px solid #3b82f6;
}

/* AI message */
.chat-message.assistant {
    background: #f5f5f5;
    border-left: 3px solid #10b981;
}

/* Analysis modal */
.analysis-modal {
    background: white;
    border: 1px solid #ddd;
    max-width: 500px;
}

.sentiment-badge.positive { background: #e8f5e9; color: #2e7d32; }
.sentiment-badge.neutral { background: #f5f5f5; color: #616161; }
.sentiment-badge.negative { background: #ffebee; color: #c62828; }
```

## Implementation Notes

### Contact ID Tracking
The UI tracks the current `contact_id` from incoming transcript data:
```javascript
let currentContactId = null;

function addTranscriptEntry(data) {
    // Extract contact_id from incoming data
    trackContactId(data);
    // ... existing logic
}
```

### Chat History Management
```javascript
function appendChatMessage(role, content) {
    // Add message to chat UI
}

function clearChatHistory() {
    // Reset when contact changes
    currentConversationId = null;
}
```

### Responsive Design
- Chat panel stacks below transcript on screens < 768px
- Analysis modal is full-screen on mobile
- Touch-friendly button sizes (min 44px)

## File Changes

### `client/index.html`
1. Add Analyze button to AI Chat panel header
2. Chat panel always visible (no toggle)
3. Analysis results displayed as card in chat (no modal)
4. Add CSS for new components
5. Add JavaScript for API calls and UI interactions

## Accessibility

- Analyze button: `aria-label="Analyze transcript"`
- Chat panel: `aria-label="AI Chat"`, `role="complementary"`
- Chat input: `aria-label="Type a message to AI"`
