# AI Transcript UI Components

## Status
Pending

## Description
Add UI components to the web interface for AI-powered transcript analysis and chat:
1. **Analyze Button** - One-click analysis of the current transcript
2. **Chat Panel** - Interactive side panel for chatting with AI about the transcript

## Dependencies
- Feature 6: Transcript Storage (stores segments for retrieval)
- Feature 7: AI Transcript Analysis & Chat (backend API)

## UI Components

### 1. Analyze Button
A button in the header that triggers transcript analysis.

**Location**: Header, next to logout button

**Behavior**:
- Click → Call `POST /transcripts/{contact_id}/analyze`
- Show loading spinner while processing
- Display results in a modal/popup

**Analysis Result Modal**:
```
┌─────────────────────────────────────────────┐
│ Transcript Analysis              [×]        │
├─────────────────────────────────────────────┤
│ Summary                                     │
│ ─────────                                   │
│ Customer called about a billing issue...   │
│                                             │
│ Sentiment: [Neutral]                        │
│                                             │
│ Key Topics                                  │
│ ─────────                                   │
│ • Billing  • Refund  • Account             │
│                                             │
│ Action Items                                │
│ ─────────                                   │
│ ☐ Process refund within 3-5 days           │
│ ☐ Send confirmation email                  │
│                                             │
│ Satisfaction Score: 7.5/10                 │
│ ████████░░                                  │
└─────────────────────────────────────────────┘
```

### 2. Chat Panel
A collapsible side panel for interactive Q&A about the transcript.

**Location**: Right side of transcript container (collapsible)

**Layout**:
```
┌─────────────────────────────────────────────────────────────────┐
│ Real-time Transcript                    [Analyze] [💬 Chat]    │
├─────────────────────────────────────────────────────────────────┤
│ Live Caption                                                    │
├───────────────────────────────────────┬─────────────────────────┤
│                                       │ AI Chat           [×]   │
│ Transcript entries...                 │ ───────────────────────│
│                                       │ 🤖 How can I help you  │
│ CUSTOMER: Hello, I need help...       │    with this call?     │
│                                       │                         │
│ AGENT: Hi there, let me help...       │ 👤 What was the        │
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
| Collapsed | Only toggle button visible `[💬]` |
| Expanded | Full panel with chat history |
| Loading | Typing indicator `🤖 ...` |
| Error | Error message with retry option |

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
    width: 350px;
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
The UI needs to track the current `contact_id` from incoming transcript data:
```javascript
let currentContactId = null;

function addTranscriptEntry(data) {
    // Extract contact_id from incoming data
    if (data.ContactId) {
        currentContactId = data.ContactId;
    }
    // ... existing logic
}
```

### Chat History Management
```javascript
const chatHistory = [];  // Store for multi-turn conversation

function appendChatMessage(role, content) {
    chatHistory.push({ role, content });
    // Render to UI
}

function clearChatHistory() {
    chatHistory.length = 0;
    currentConversationId = null;
}
```

### Responsive Design
- Chat panel collapses to icon on screens < 768px
- Analysis modal is full-screen on mobile
- Touch-friendly button sizes (min 44px)

## File Changes

### `client/index.html`
1. Add Analyze button to header
2. Add Chat toggle button to header
3. Add Analysis modal HTML
4. Add Chat panel HTML
5. Add CSS for new components
6. Add JavaScript for API calls and UI interactions

## Accessibility

- Analyze button: `aria-label="Analyze transcript"`
- Chat panel: `aria-label="AI Chat"`, `role="complementary"`
- Modal: `role="dialog"`, `aria-modal="true"`
- Chat input: `aria-label="Type a message to AI"`
- Keyboard navigation: Escape to close modal/panel
