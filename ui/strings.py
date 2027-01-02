"""Centralised UI strings (P2 prompt rule: one module, English, sentence case).

Editor and shell pages must not hard-code their own sentence strings; this is
the single place that a later French translation touches.

Context: smart replay is implemented but default-off, behind the Settings switch
(2026-12-09), and typing runs as the `TYPE_TEXT` step kind on a named window with
a non-password text control. `docs/known_limits.md` lists what still does not
work.
"""

from __future__ import annotations

# --- Shell and pages --------------------------------------------------------
APP_TITLE = "Once"
SIDEBAR_HOME = "Home"
SIDEBAR_AUTOMATIONS = "My automations"
SIDEBAR_ACTIVITY = "Activity"
SIDEBAR_SETTINGS = "Settings"

FOOTER_READY = "Ready"
FOOTER_RUNNING = "Running…"
FOOTER_ATTENTION = "Needs attention"

# --- Demonstration banners ----------------------------------------------------
DEMO_FINISHED_TITLE = "Demonstration finished"
DEMO_FINISHED_BODY = "The demonstration ran successfully. Nothing on your computer was changed."
DEMO_STOPPED_TITLE = "Demonstration stopped"
DEMO_FAILED_TITLE = "Demonstration failed"

# --- Home -------------------------------------------------------------------
HOME_TITLE = "What do you want to automate?"
HOME_SUBTITLE = "Choose how to show Once the task. You can build the steps yourself or record them."
HOME_CARD_CREATE_TITLE = "Build it yourself"
HOME_CARD_CREATE_BODY = "Add clear steps on a visual canvas, then preview and save the automation."
HOME_CARD_CREATE_ACTION = "Build an automation"
HOME_CARD_RECORD_TITLE = "Record a task"
HOME_CARD_RECORD_BODY = (
    "Show Once the task once. Your recording stays on this PC and needs review before it can run."
)
HOME_CARD_RECORD_ACTION = "Start with a recording"
HOME_RECENT_LIST_TITLE = "Your recent runs"
HOME_RECENT_EMPTY = "No runs yet. Save an automation, then run it from My automations."
RECORDING_PAGE_TITLE = "Record a task"
RECORDING_PAGE_SUBTITLE = (
    "Show Once the task once. Recording stays on this PC and becomes a draft for review."
)
RECORDING_BACK = "Back to choices"
RECORDING_SAVED_NEXT = "Next: review the recording before turning it into steps."
ANALYSIS_LOCAL_TITLE = "Used the local draft"
ANALYSIS_LOCAL_BODY = "Cloud analysis is not configured; Once used the local draft."
HOME_RUN_SUCCEEDED = "Succeeded"
HOME_RUN_FAILED = "Failed"
HOME_RUN_CANCELLED = "Cancelled"

# --- My automations ----------------------------------------------------------
MY_TITLE = "My automations"
MY_SUBTITLE = "Open, preview and run the automations you have saved."
MY_NEW_ACTION = "New automation"
MY_CLEAR_DRAFTS = "Clear unnamed drafts"
MY_EMPTY = "No saved automations yet. Create one from Home."
MY_DETAILS_EMPTY = "Select an automation to see its details."
MY_RUN = "Run"
MY_RUN_CONFIRM = "Confirm run?"
MY_RUN_RUNNING = "Running…"
MY_OPEN = "Open"
MY_PREVIEW = "Preview"
MY_LAST_RUN_PREFIX = "Last run"
MY_NOT_RUN = "Not run yet"
MY_BANNER_ERROR_TITLE = "Automation problem"
MY_APPROVAL_WAITING = "Waiting for your approval before this run starts."
MY_RUN_HINT_TITLE = "Pick an automation first"
MY_RUN_HINT_BODY = "Select an automation in the list, then press Run."
MY_SAVED_PREFIX = "Saved"
MY_UNREADABLE_TITLE = "Files need attention"
MY_UNREADABLE_BODY = "These saved files could not be read as automations:"
MY_UNREADABLE_LINE = "• {file}: {reason}"
MY_UNREADABLE_MORE = "…and {count} more."
MY_DELETE_HINT_TITLE = "Pick an automation first"
MY_DELETE_HINT_BODY = "Select an automation in the list, then press Delete."
MY_DELETE_ERROR_TITLE = "Automation not deleted"

# --- Activity ----------------------------------------------------------------
ACTIVITY_TITLE = "Activity"
ACTIVITY_SUBTITLE = "A readable history of the runs you started."
ACTIVITY_EMPTY_LIST = "No runs yet — try the demonstration from Home."
ACTIVITY_EMPTY_HEADING = "No runs yet"
ACTIVITY_EMPTY_BODY = "Runs you start will appear here."
ACTIVITY_CLEAR_ALL = "Clear all runs"
ACTIVITY_DETAILS_EMPTY = "Select a run to see details."

# --- Settings ---------------------------------------------------------------
SETTINGS_TITLE = "Settings"
SETTINGS_SUBTITLE = "Configure how Once works for you."
SETTINGS_CASES_LABEL = "Acceptance cases file"
SETTINGS_ARGV_LABEL = "Checker command line"
SETTINGS_TIMEOUT_LABEL = "Timeout per case (seconds)"
SETTINGS_WORKTREE_LABEL = "Worktree directory for reruns"
SETTINGS_SAVE_CONFIG = "Save configuration"
SETTINGS_CLOSE_PANEL = "Close"
SETTINGS_CONFIG_SAVED_TITLE = "Checker configuration saved"
SETTINGS_CONFIG_SAVED_BODY = "The acceptance checker is configured in your data folder."
SETTINGS_NO_DATA_DIR_TITLE = "Checker not configured"
SETTINGS_NO_DATA_DIR_BODY = (
    "Once could not find its data folder on this machine, so the checker"
    " cannot be configured here yet."
)

# --- Banners (what happened / what to do next) -------------------------------
# The banner shows a severity icon, never the word: text badges read as labels.
BANNER_INFO = "info"
BANNER_SUCCESS = "success"
BANNER_WARNING = "warning"
BANNER_ERROR = "error"

# --- Create automation -------------------------------------------------------
CREATE_TITLE = "Create automation"
CREATE_QUESTION = "What would you like Once to do?"
CREATE_PLACEHOLDER = "Example: Open my invoices folder and identify PDF files."
CREATE_HINT = "Once will prepare a plan for your review before any action is executed."
CREATE_BUTTON = "Create automation"
CREATE_NOT_AVAILABLE_TITLE = "Not available yet"
CREATE_NOT_AVAILABLE_BODY = (
    "Once cannot turn a typed description into an automation yet."
    " Nothing was created. You can open a saved automation on My automations;"
    " building automations arrives with the visual editor."
)
CREATE_RECORD_TITLE = "Record a task"
CREATE_RECORD_BODY = "Show Once what to do. Recording saves a redacted local event log for review."
CREATE_RECORD_START = "Start recording"
CREATE_RECORD_STOP = "Stop recording"
CREATE_RECORDING_ACTIVE = "Recording is active. Perform the task, then choose Stop recording."
CREATE_RECORDING_SAVED = (
    "Recording saved locally. It still needs review before it can become runnable steps."
)
RUN_CANCELLED_MESSAGE = "The run was cancelled before it finished."

# --- Editor -----------------------------------------------------------------
EDITOR_RENAME_ERROR_TITLE = "Name not applied"
EDITOR_RENAME_EMPTY_MESSAGE = "An automation needs a name. The previous name was kept."
EDITOR_EDIT_ERROR_TITLE = "Changes not applied"
EDITOR_UNSAVED_TITLE = "Unsaved changes"
EDITOR_UNSAVED_BODY = "Save your changes, discard them, or stay in the editor."
EDITOR_SAVE = "Save"
EDITOR_DISCARD = "Discard"
EDITOR_STAY = "Stay"
EDITOR_RUN = "Run automation"
EDITOR_RUN_SAVE_FIRST_TITLE = "Save before running"
EDITOR_RUN_SAVE_FIRST_BODY = "Save this automation first. Once saved, run it from My automations."
EDITOR_RUN_STARTED = "Automation is running."
EDITOR_RUN_SUCCEEDED = "Automation finished successfully."
EDITOR_RUN_OBSERVED = "Observation only — nothing was performed."
EDITOR_RUN_FAILED = "Automation could not finish."
EDITOR_CANCEL_RUN = "Cancel run"
EDITOR_RUN_CANCELLED = "Automation was cancelled."
EDITOR_INSPECTOR_STEPS = "step"
EDITOR_INSPECTOR_NO_TARGET = "no target"
EDITOR_INSPECTOR_TARGET_UNREADABLE = "target the editor cannot show"
EDITOR_INSPECTOR_KIND_READ_ONLY = "Read-only"
EDITOR_INSPECTOR_KIND_MUTATING = "Changes your computer"
EDITOR_INSPECTOR_MUTATING_NOTE = (
    "This step changes your computer. Once asks for approval before it can run."
)

# --- Review -----------------------------------------------------------------
REVIEW_EDIT = "Edit automation"
REVIEW_APPROVE = "Approve draft and edit"
REVIEW_TITLE_DRAFT = "Review draft"
REVIEW_TITLE_SAVED = "Automation details"
# --- lane B strings ---
REVIEW_PREVIEW_PROBLEM_TITLE = "This proposal cannot be reviewed yet"
REVIEW_SAVE_ERROR_TITLE = "Approval did not finish"
REVIEW_APPROVED_TITLE = "Proposal approved"
REVIEW_APPROVED_BODY = "Saved as {name}. Run it from My automations."
REVIEW_DELETE_ERROR_TITLE = "Automation not deleted"
REVIEW_INCLUDE_STEP = "Include this step"
REVIEW_INCLUDE_STEP_TOOLTIP = "Uncheck to leave this step out when Once saves the task."
REVIEW_STEP_SKIPPED = "Skipped"
REVIEW_NOTHING_TO_APPROVE_TITLE = "Nothing to approve"
REVIEW_NOTHING_TO_APPROVE_BODY = "Keep at least one step before approving this task."

# --- Destructive actions ----------------------------------------------------
DELETE_ACTION = "Delete"
RERUN_ACTION = "Run again"
STOP_RUN_ACTION = "Stop"
STOP_RUN_HINT = "Stop after the current step, or press Ctrl+Alt+Q anywhere."
DELETE_CANCEL = "Cancel"
DELETE_CONFIRM_TITLE = "Confirm delete"

DESKTOP_APPROVAL_TITLE = "Permission needed to act on the desktop"
DESKTOP_APPROVAL_LEAD = (
    "This automation can act on your desktop outside Once. Approve it before it may run."
)
DESKTOP_APPROVAL_STEPS_HEADING = (
    "The approved run may perform exactly these actions, in this order:"
)
DESKTOP_APPROVAL_KIND_LAUNCH_APPLICATION = "Launch an application"
DESKTOP_APPROVAL_KIND_CLOSE_APPLICATION = "Close the application launched by this run"
DESKTOP_APPROVAL_KIND_CLICK_UI_ELEMENT = "Click an item on screen"
DESKTOP_APPROVAL_KIND_TYPE_TEXT = "Type text"
DESKTOP_APPROVAL_KIND_PRESS_SHORTCUT = "Press a keyboard shortcut"
DESKTOP_APPROVAL_KIND_LAUNCH_BROWSER = "Open a browser"
DESKTOP_APPROVAL_KIND_NAVIGATE_BROWSER = "Go to a page in the browser"
DESKTOP_APPROVAL_KIND_INTERACT_PAGE_ELEMENT = "Interact with a page element"
DESKTOP_APPROVAL_KIND_FALLBACK = "Perform a desktop action"
DESKTOP_APPROVAL_STEP_TEMPLATE = '{action} · step "{step_name}"'
DESKTOP_APPROVAL_BINDING_NOTE = (
    "Approval covers only the actions listed here, for exactly this run. "
    "Press Ctrl+Alt+Q anytime while running to stop immediately."
)
DESKTOP_APPROVAL_REJECTED_TITLE = "This automation cannot be approved"
DESKTOP_APPROVAL_APPROVE = "Approve for this run"
DESKTOP_APPROVAL_CANCEL = "Do not run"
DESTRUCTIVE_STEP_CONFIRM_TEMPLATE = 'I confirm: step "{step_name}" may delete or change data.'
EDITOR_RUN_FAILED_STEP_TEMPLATE = "{step_name}: {reason}"
DESKTOP_APPROVAL_DESTRUCTIVE_LEAD = (
    "These steps can delete or change data. Tick each one to allow it for this run only."
)

# --- Repair -----------------------------------------------------------------
REPAIR_ACTION = "Repair"
REPAIR_TITLE = "Repair a failed step"
REPAIR_SUBTITLE = (
    "Point at the control that changed. Once reads it and replaces that one step, "
    "then you approve the new target before anything runs again."
)
REPAIR_EMPTY_HEADING = "No failed step to repair"
REPAIR_EMPTY_BODY = "Open Activity and choose Repair on a run that failed at one step."
REPAIR_EMPTY_ACTION = "Go to Activity"
REPAIR_STEP_HEADING = "The step that failed"
REPAIR_TARGET_HEADING = "The control you picked"
REPAIR_PICK = "Point at the control (Ctrl+Alt+P)"
REPAIR_PICK_HINT = "Move the pointer over the control, then press Ctrl+Alt+P. Once only reads it."
REPAIR_PICKING = "Waiting for Ctrl+Alt+P. Nothing is clicked or typed."
REPAIR_STOP_PICK = "Stop pointing"
REPAIR_SAVE_TARGET = "Save this target for this step"
REPAIR_RETRY = "Approve and retry this step"
REPAIR_RETRYING = "Retrying from the failed step"
REPAIR_RETRYING_BODY = "Nothing before this step runs again."
REPAIR_BACK = "Back to Activity"
REPAIR_NO_TARGET = "No new control has been picked yet."
REPAIR_NO_STORED_TARGET = "This step has no saved control to replace."
REPAIR_PICK_READY = "Save the target, then approve the retry; nothing has run yet."
REPAIR_PICK_READY_TITLE = "Control read"
REPAIR_SAVED_TARGET_HINT = (
    "The target you saved for this step is restored. Point again to replace it."
)
REPAIR_SAVED_TARGET_TITLE = "Saved target restored"
REPAIR_SAVED_TARGET_BODY = (
    "Approve the retry to run this step and the steps after it, or point at a new control first."
)
REPAIR_STALE_TARGET_TITLE = "The saved target is out of date"
REPAIR_STALE_TARGET_BODY = (
    "This automation changed after the target was saved. Point at the control again; "
    "nothing will run."
)
REPAIR_TARGET_SAVED = "Target saved for this step"
REPAIR_TARGET_SAVED_BODY = (
    "Approve the retry to run this step and the steps after it. Earlier steps are skipped."
)
REPAIR_HISTORY_HEADING = "Earlier repairs for this automation"
REPAIR_HISTORY_EMPTY = "No repair has been recorded for this automation yet."
REPAIR_PICK_FAILED_TITLE = "That control cannot be used"
REPAIR_PICK_UNAVAILABLE_TITLE = "Pointing is not available"
REPAIR_PICK_UNAVAILABLE_BODY = (
    "Once could not start the pointing shortcut on this computer, so no target can be picked."
)
REPAIR_SAVE_FAILED_TITLE = "The target was not saved"
REPAIR_APPROVAL_FAILED_TITLE = "This retry cannot be approved"
REPAIR_RETRY_FAILED_TITLE = "The retry did not finish"
REPAIR_RETRY_DONE_TITLE = "Retry finished"
REPAIR_BUSY_TITLE = "A repair is still running"
REPAIR_BUSY_BODY = "Press Stop or wait for this retry to finish before repairing another run."
REPAIR_NO_FAILURE_TITLE = "This run did not fail at one step"
REPAIR_NO_FAILURE_BODY = (
    "Only a run that stopped on a step can be repaired. Choose another run in Activity."
)

# --- Pick one and run outcome ------------------------------------------------
PICK_ONE_TITLE = "Which control did you mean?"
PICK_ONE_BODY = (
    "Once found more than one control that could match. Choose the one you meant; "
    "nothing runs until the automation is approved again."
)
PICK_ONE_HINT = "Pick the control you meant; nothing is clicked right away."
PICK_ONE_CHOOSE = "Use this control"
PICK_ONE_CANCEL = "Keep looking"
PICK_ONE_SELECTED_TITLE = "Control chosen"
PICK_ONE_SELECTED_BODY = "Review the automation before it can run."

RUN_REPORT_TITLE = "What happened"
RUN_REPORT_SUBTITLE = "What Once did, step by step. Nothing on this page can run the automation."
RUN_REPORT_STEPS_HEADING = "Steps"
RUN_REPORT_STARTED = "Started"
RUN_REPORT_FINISHED = "Finished"
RUN_REPORT_READ_ONLY = "Read-only. This page only shows what was recorded."
RUN_REPORT_UNTITLED = "Untitled automation"
RUN_REPORT_STEP_FALLBACK = "Step"
RUN_REPORT_UNKNOWN_OUTCOME = "Unknown outcome"
