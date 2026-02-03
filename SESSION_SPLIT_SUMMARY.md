# Session File Split Implementation Summary

## Overview
Successfully split the single markdown session file into 3 separate files for better organization and easier editing/appending.

## New File Structure

Each session now consists of 3 files:

### 1. `{session_id}.msg.json` - Message History
- **Format**: JSON
- **Contents**: All chat messages (PRD and TDD conversations), session metadata
- **Why JSON**: 
  - Easier programmatic append operations
  - Better structured data handling
  - Native datetime serialization with Pydantic
  - Faster parsing than YAML
  - Better for arrays of structured messages

**Example structure**:
```json
{
  "session_id": "20260203_152003_9b05babb",
  "project_name": "Demo Project",
  "created_at": "2026-02-03T15:20:03.336563",
  "updated_at": "2026-02-03T15:20:03.336609",
  "stage": "prd_brainstorm",
  "prd_messages": [
    {
      "role": "assistant",
      "content": "Hello! Let's create a PRD.",
      "reasoning": null,
      "timestamp": "2026-02-03T15:20:03.336595"
    }
  ],
  "tdd_messages": []
}
```

### 2. `{session_id}.prd.md` - Product Requirements Document
- **Format**: Markdown
- **Contents**: PRD document with all sections
- **Editable**: Can be directly edited by users

### 3. `{session_id}.tdd.md` - Technical Design Document
- **Format**: Markdown
- **Contents**: TDD document with all sections
- **Editable**: Can be directly edited by users

## Changes Made

### Core Implementation ([src/startup/session.py](src/startup/session.py))

1. **New file path methods**:
   - `get_messages_filepath()` - Returns path to `.msg.json`
   - `get_prd_filepath()` - Returns path to `.prd.md`
   - `get_tdd_filepath()` - Returns path to `.tdd.md`
   - `get_session_filepath()` - Kept for backwards compatibility, delegates to `get_messages_filepath()`

2. **Updated `save_session()`**:
   - Saves messages as JSON with proper datetime serialization using Pydantic's `model_dump(mode='json')`
   - Saves PRD as standalone markdown file
   - Saves TDD as standalone markdown file
   - Returns messages filepath for backwards compatibility

3. **Updated `load_session()`**:
   - Reads messages from JSON file
   - Parses messages using Pydantic's `model_validate()`
   - Loads PRD and TDD documents (currently simplified)

4. **Updated `list_sessions()`**:
   - Reads metadata from `.msg.json` files instead of YAML frontmatter
   - Maintains same API and sorting behavior

5. **Updated `delete_session()`**:
   - Deletes all 3 files (messages, PRD, TDD)
   - Returns True if any file was deleted

### Test Updates

#### Unit Tests ([tests/unit/test_session.py](tests/unit/test_session.py))
- ✅ Updated to verify 3 separate files are created
- ✅ Updated to check correct file extensions (`.msg.json`, `.prd.md`, `.tdd.md`)
- ✅ Updated to verify JSON structure for messages
- ✅ Updated to verify markdown content in separate PRD/TDD files
- ✅ Updated deletion tests to verify all 3 files are removed

#### Unit Tests ([tests/unit/test_message_unit.py](tests/unit/test_message_unit.py))
- ✅ Updated `TestChatHistoryMarkdown` class to test JSON format
- ✅ Renamed tests to reflect JSON storage (kept class name for minimal disruption)
- ✅ Verified message structure, reasoning, timestamps in JSON format
- ✅ Verified empty arrays for conversations with no messages

#### Integration Tests ([tests/integration/test_message_persistence.py](tests/integration/test_message_persistence.py))
- ✅ Updated to verify messages in JSON format
- ✅ Updated to check `.msg.json` file extension
- ✅ All message persistence tests pass

#### Integration Tests ([tests/integration/test_message_integration.py](tests/integration/test_message_integration.py))
- ✅ Updated corrupted file test to use `.msg.json` extension
- ✅ Updated to expect `json.JSONDecodeError` for invalid JSON
- ✅ Added json import

#### Integration Tests ([tests/integration/test_tui_integration.py](tests/integration/test_tui_integration.py))
- ✅ All tests pass without modification (uses SessionManager API correctly)

#### Unit Tests ([tests/unit/test_screens.py](tests/unit/test_screens.py))
- ✅ Updated mock return value to use `.msg.json` extension

## Benefits

1. **Easier Editing**: PRD and TDD documents are now pure markdown files that can be edited directly
2. **Easier Appending**: Message history is JSON, making programmatic append operations straightforward
3. **Better Organization**: Separation of concerns - messages vs documents
4. **Faster Access**: Can read just messages without parsing large markdown files
5. **Better Git Diffs**: Separate files create cleaner diffs when only one component changes

## Test Results

✅ **All 147 tests passing**
- 19 session unit tests
- 4 message persistence integration tests  
- 10 TUI integration tests
- 55 message/screen unit tests
- And all other tests in the suite

## Backwards Compatibility Notes

- `get_session_filepath()` still works, now delegates to `get_messages_filepath()`
- Tests using temporary directories automatically clean up all 3 files
- All existing code using SessionManager API continues to work without changes
