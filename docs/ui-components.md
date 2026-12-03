# Management UI components

Management screens extend the authenticated shell through the shared management layout. Use Django includes for repeated markup and the existing control and color tokens rather than copying an entire screen.

| Component | Use |
| --- | --- |
| `layout/page_heading.html` | Page title, description, optional icon and optional action include. The section's `aria-labelledby` matches `heading_id`. Used by Users, Roles and Audit. |
| `layout/empty_state.html` | Centered empty-state icon, heading, description and optional action include. Use distinct messages for an empty collection and an empty search. |
| `layout/dialog.html` | Native dialog with a unique ID, labelled heading and body include. Load `core/dialog.js` once; match the opener's `data-open-dialog` to the ID. Keep a real URL on the opener for the no-script fallback. |
| `users/account_form.html` | Shared account form for the dialog and standalone editor, backed by the same Django form and POST endpoint. Server-side errors are shown in the standalone editor; successful creation goes to account details. |

| `layout/pagination.html` | Shared page controls for Users, Roles and Audit. Pass a Django `page_obj`, the validated `filters` QueryDict and a unique `pagination_label`. Use `apps.core.pagination.table_page` for the 10-row default. |

Keep domain-specific fields, filters and table rows in their own module. Reuse the existing shell, icons and permission-aware navigation instead of duplicating them.
