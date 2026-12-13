Date: 10-02-2026
Prompt: For Story 7 Task 1, can you write the code for a simple trip invitation page? I want to add it manually, so please don't edit any files. Create TripInvitePage.tsx and add the /trips/:trip_id/invite route in main.tsx. It should have a username input, basic validation, and local success feedback, but no backend calls yet. Match our Figma design and existing CSS variables, and keep it simple. Don't add the participants page, navbar, notifications, or unrelated features. Show me the full page code, route change, any CSS, and where each part goes. Use snake_case for our variables where it makes sense.

Date: 10-02-2026
Prompt: Can you make three small changes to the proposed invitation page? Remove useParams and any visible trip ID or trip context, and rename trimmed to trimmed_username. Keep the route, validation, success message, and styling the same. Just show me the updated code; don't edit files.

Date: 10-04-2026
Prompt: Let's do Story 7 Task 2, the backend for creating trip invitations. Please write the code for me to add manually, without changing the repository. Keep it in server/app.py for now and follow the existing Flask/SQLAlchemy style. I need a basic TripInvitation model storing trip_id, invitee_username, and a status that defaults to pending, plus POST /api/trips/<int:trip_id>/invitations. Validate the username, reject duplicate pending invitations for the same trip and user, save valid invitations, and return appropriate JSON/status codes. Don't add user or trip foreign keys, authentication, participants, notifications, accept/decline behavior, or frontend work; those are outside this task. Keep the code straightforward, use snake_case, and include only comments/docstrings needed by our checks. Check compatibility with the current app.py and tell me exactly what to insert and where.

Date: 10-04-2026
Prompt: One adjustment to the invitation endpoint: the request JSON should use {"username": "..."}, not invitee_username. Keep the model/database field named invitee_username and update the validation message. Show me just the corrected route; don't edit any files.

Date: 10-04-2026
Prompt: Now can you write the code for the part of Story 7 Task 3 we can do before the other trip and user features are ready? I want to add it myself, so don't change any files. In server/app.py, add a TripParticipant model with an integer ID, trip_id, username (String(255)), and a unique constraint on trip_id plus username. Add POST /api/trips/<int:trip_id>/participants to accept a username, trim it, reject blanks (400) and duplicates (409), and save the participant (201). Also add GET for that same path to return {"participants": [{"username": "..."}]} or an empty list. Don't add foreign keys or build the missing User/Trip/Itinerary/auth pieces, the participant UI, removal, tests, or invitation acceptance yet. Keep the existing invitation code unchanged. Follow our current code style, show me exactly where the additions go, and include the Alembic commands I should run afterward. Don't create a migration file yourself.

Date: 10-07-2026
Prompt: Can you finish the remaining Story 7 invitation and participant functionality on story-7-finish-participants? Work with the existing auth, trip, invitation, and participant code, and don't disturb the AWS or Docker setup. Connect TripInvitePage to the invitation API using the trip ID from the route, check that invited usernames exist, and handle duplicate invitations and other errors. Add the participant removal endpoint and a Remove button that updates the list after success. Make sure the participant list and trip details route still work. Story 8 will handle accepting/declining invitations, so don't build that here. Check what trip/itinerary access control is actually possible with the current code; if something depends on unfinished teammate work, tell me rather than inventing it. Add focused tests for invitation creation, invalid and duplicate invites, adding/listing/removing participants, and removal of nonexistent users. Don't rewrite old migrations or unrelated code. Run backend tests, frontend lint/build, and show me the changes and any remaining blockers. Don't commit or push.

Date: 10-07-2026
Prompt: For Story 7, keep invitations pending until Story 8 handles acceptance. Please remove the code that automatically adds a TripParticipant when an invitation is created, and update the invitation test to check that no participant is created yet. Also disable the participant DELETE endpoint and hide the Remove button for now, since we don't have the trip ownership checks in place. Keep the participant model and list endpoint. Run the backend tests and frontend checks, but don't commit or push.

Date: 10-08-2026
Prompt: My commit was blocked by two Ruff E501 line-length errors in server/app.py, and the hooks reformatted some files. Can you fix the remaining errors, keep the functionality the same, and run pre-commit on all files? Don't make unrelated changes or commit/push. Let me know whether everything passes.

Date: 10-09-2026
Prompt: Please implement Story 12 Task 4 on story-12-activity-backend. Nathaniel confirmed that activities need title, date (YYYY-MM-DD), start_time and end_time (HH:MM), and location. Add an Activity model tied to a trip, the Alembic migration, POST /api/trips/<trip_id>/activities, PATCH /api/trips/<trip_id>/activities/<activity_id>, and backend tests. POST should require all five fields; PATCH should allow partial updates. Validate dates, times, and required text, but don't add trip-date restrictions unless the requirements already call for them. Leave GET/DELETE and the frontend to the teammates handling those tasks. Follow our naming conventions, account for the existing authorization dependency, and make sure the migration works with main. Run tests and formatting/lint checks. Don't commit or push; report what changed.

Date: 10-09-2026
Prompt: Can you check the uncommitted Story 12 backend changes against main and fix any actual problems? Make sure POST and PATCH save all five fields, PATCH checks the resulting start/end times, invalid JSON types return 400 instead of 500, the model and migration match, and tests clean up their records. Also check for scope creep or security issues. Run the relevant tests again and tell me what you fixed. Don't commit or push.

Date: 10-09-2026
Prompt: Let's implement the Story 34 friend-request backend on story-34-friend-requests. Add a FriendRequest model/migration and endpoints to send a request, list incoming and outgoing requests, accept or decline, list friends, and retract a pending request or remove a friendship. Add tests for authentication, authorization, duplicates, validation, and the different request states. Always identify the acting user from the session, not a username sent by the client. Accept and decline should map to their respective statuses; users should be able to request again after a decline without violating uniqueness. Prevent duplicate pending requests and friendships in either direction. Keep this backend-only and don't create profile/search pages. Check the current migration head, avoid unrelated changes, run migrations/tests/lint, and report any dependencies. Don't commit or push.

Date: 10-13-2026
Prompt: Please finish my Story 7 tasks using the Sprint 1 Plan, backlog, and design documents in reference-docs. On story-34-friend-requests, add an owner-only Invite User link on TripDetailsPage; require login and ownership to send invitations; allow existing participants to view trip details and itinerary without granting editing rights; and show the participant list to authorized users. Implement owner-only participant removal in the API and UI, with confirmation and immediate removal from the list. Removed participants should lose access to the trip and itinerary. Add tests for ownership, access, invitations, and removal, replacing the old 501 test. Story 8 handles accepting/declining invitations, so leave that workflow alone. Keep the changes limited to Story 7, don't reset my database, and run the tests/build/lint. Show me what changed and what remains incomplete. Don't commit or push yet.

Date: 10-13-2026
Prompt: Please implement my Story 18 organization-type tasks. The types are Family, Travel agency, School, and Club. Add a type selector to NewOrgPage and EditOrgPage, save it through the existing API, and prefill the saved value when editing. Update the Organization model, create a migration, and validate/return the type in the create, update, and GET endpoints. Existing organizations without a type should still work. Add tests for each valid type, invalid values, editing/persistence, API responses, and existing authorization rules. Don't do Nathaniel's Tasks 3 or 4 or unrelated work. Create story-18-organization-types from the latest local main without bringing over Story 7 changes, and leave the story-34 branch/stashes alone. Don't reset my database or commit/push. Run backend tests, frontend build, and lint, then report the files and results.

Date: 10-13-2026
Prompt: Before committing Story 18, can you fix its migration dependency? The organization-type migration currently depends on the Story 34 friend-request merge migration, which means Story 18 can't merge independently. Check main's actual Alembic revision graph, make the organization migration depend on the correct main revision, and remove the two copied Story 34 migration files from this branch only. Don't touch the real Story 34 branch or my development database; use a separate test database if needed. Verify the migration works from main, check that the diff contains only Story 18 work, and rerun the relevant tests. Don't commit or push.

Date: 10-13-2026
Prompt: Please finish my Story 34 friend-request frontend tasks on story-34-friend-requests. Build a Friends page at /friends where users can send requests by username, see incoming requests, accept or deny them, and see clear success/error/loading states. Reuse the existing friend-request API and prevent accidental double submissions. Add a small pending-request count on the Friends navigation link and keep it updated after actions; we don't need a separate notification center or aggressive polling. Make the send-request UI reusable for the search/profile pages Howell is building, but don't build his pages. Check the Sprint 1 Plan's wording on denied requests; if they must be deleted rather than stored as declined, update the backend and tests accordingly. Keep existing auth behavior and tests, add focused coverage as needed, and run the backend suite plus frontend build/lint. Preserve other branches and stashes, don't commit/push, and tell me what's done or still dependent on Story 35.

Date: 10-14-2026
Prompt: Story 34 looks ready. Before committing, check whether the Friends notification count updates immediately when a request is accepted or denied, without needing a reload or window-focus event. If it doesn't, fix that. Confirm only Story 34 files changed and rerun the tests/build. Then stage just those files and commit as "feat: complete friend requests and notifications (Story #34)". Don't push or touch other branches/stashes. Send me the commit hash and any migration concerns.

Date: 10-14-2026
Prompt: Can you fix two Story 7 authorization gaps on story-7-invitations-participants before we push? POST /api/trips/:trip_id/participants should require login and prevent unrelated users from adding participants. GET for that endpoint should only allow the owner and authorized participants to see the list. Keep the intended invitation/participant flow intact and don't implement Story 8. Add tests for logged-out and unrelated users plus authorized access, and rerun the backend suite, frontend build, and lint. If this conflicts with Story 8's future acceptance flow, stop and explain first. Keep the changes limited to Story 7; amend the existing unpushed commit if appropriate, but don't push or modify the database.

Date: 10-14-2026
Prompt: Now that PR 29 is merged, can you make a small follow-up for the Story 7 invitation UI? Start a fresh branch from origin/main and leave the other branches and stashes alone. Add a Back button to the invitation screen. After someone accepts an invitation, take them to the trip details page and show a success message there. Keep declining invitations and existing error handling working, and match the current styling. Don't change unrelated stories, models, migrations, or backend endpoints unless necessary. Run the frontend checks, review the diff, and commit locally. Don't push or open a PR yet; send me the changed files and commit hash.

Date: 10-14-2026
Prompt: On story-7-invite-ui-followup, please add an Invitations link to the existing navbar that goes to /invitations and works with the current desktop/mobile layout. Also add credentials: 'include' to the invitation-related fetch calls in TripDetailsPage and TripInvitePage so session cookies work across origins. Keep local behavior and error handling intact. Check that users can find their invitations, accept/decline, get redirected after accepting, see the success message, and use Back. Run frontend build/lint and relevant backend tests, then amend the local commit if everything passes. Don't push or change other branches.

Date: 10-14-2026
Prompt: PR 33 for activity deletion is merged, but participants still see the Delete option in the itinerary even though only owners can delete activities. Please fix the frontend so Delete only appears for trip owners, using the ownership pattern from TripDetailsPage. Update ItinViewPage and ActivityCard, without changing backend permissions. Make sure owners can still delete and participants can still view the itinerary. Start from the latest main, run tests/build/lint, and keep the diff small. Commit and push the fix, then open a follow-up PR, but don't merge it.

Date: 10-14-2026
Prompt: Can you fix the Edit Trip/Edit Activity permission issues we found? In EditTripPage, add credentials: 'include' to the GET and POST requests. In TripDetailsPage, only show Edit Trip to the owner. In ItinViewPage and ActivityCard, only show Edit Activity to the owner, following the optional-callback pattern already used for Delete. Keep the existing edit/delete functionality and backend authorization unchanged; don't implement participants_can_edit or touch AWS files. Work from latest main on a follow-up branch, run backend tests and frontend checks, and verify participants no longer see those controls. Commit/push and open a PR, but don't merge it.

Date: 10-14-2026
Prompt: Please fix the cross-origin login/session issue. Add credentials: 'include' to the eight authenticated fetch calls we identified in TripMenuPage, OrgMenuPage, NewTripPage, and NewOrgPage. Check the rest of the frontend for the same problem and fix any other confirmed cases. Keep the changes limited to session handling, run frontend lint/build and relevant tests, and tell me which files changed. Don't commit, push, or deploy yet.

Date: 10-14-2026
Prompt: For our Sprint 1 demo, can you make the error on a removed participant's trip page clearer? Right now, if test2 tries to open /trips/2 after being removed, it says "Failed to load trip. Make sure you are logged in and try again," even though they're logged in. Check the response from the backend first. If access is already correctly denied with 403/404, just update the frontend to say something like "You don't have permission to view this trip." Keep separate messages for logged-out users, missing trips, and real network errors if possible. Don't change authorization. Test that owners and current participants can still view their trips. Keep the fix small and don't commit/push/deploy.

Date: 10-14-2026
Prompt: I found a Story 7 bug: a trip owner can invite their own username. Please fix that in the backend and show a clear message such as "You cannot invite yourself to a trip." Add a test, and make sure the invitation/acceptance/removal flows still work. While you're there, check whether duplicate pending invites or invites to existing participants are also allowed, but just report those findings rather than changing unrelated behavior. Don't commit, push, or deploy yet.

Date: 10-14-2026
Prompt: The self-invite fix looks good. Please also prevent owners from inviting someone who's already a participant in the trip. Return 409 with a clear message, and add a regression test. Keep the self-invite and duplicate-pending-invite checks working. There's also an old self-invitation for the owner of production Trip 2; investigate how to remove it safely, but don't change production data. Run the invitation tests and keep the changes minimal. Don't commit, push, or deploy.

Date: 10-14-2026
Prompt: For Story 18, the organization type saves correctly when creating or editing, but it isn't visible on the organization page or in the list. The acceptance criteria require both. Please update the frontend to display the saved type in those two places, using the existing API data if possible. Don't change the backend unless necessary, and preserve creation/editing, archiving, and permissions. Run the frontend build/tests, keep the diff small, and don't commit/push/deploy.

Date: 10-14-2026
Prompt: Please add the missing Unfriend UI for Story 34. Have GET /api/friends return each friendship's request ID alongside its existing fields. On FriendsPage, add an Unfriend button with a confirmation prompt; call the existing DELETE /api/friend-requests/:id endpoint and refresh the list afterward. Show an error if it fails. Add tests for the returned IDs and for sending a new friend request after unfriending. Keep the other friend-request and notification behavior the same, run backend tests and frontend build, and don't commit/push/deploy.

Date: 10-16-2026
Prompt: Please fix My Trips so that when a user accepts a trip invitation, the trip they joined appears under My Trips as well. Add a regression test for accepted participants seeing joined trips, and keep the existing behavior for trips they own. Run the full backend test suite and frontend build, then commit locally. Don't push or deploy; send me the test results and commit hash first.

Date: 10-16-2026
Prompt: Please update the Add Friend button so it takes the user to the Friends page with that username already filled in. Clicking it shouldn't send a request automatically; the user should still submit it from the Friends page, with all the current validation and request behavior unchanged. Run frontend build/lint and commit locally. Don't push or deploy until I approve.

Date: 10-21-2026
Prompt: Let's implement Story 2 Tasks 1 and 2. Add a Forgot Password link to the login page and create pages for requesting a password reset and entering a new password. Match the existing authentication styling, include appropriate validation and navigation, and add relevant tests. Don't commit or push yet.

Date: 10-21-2026
Prompt: Now implement Story 2 Task 3. Add the backend functionality to generate secure, expiring password reset links and send them to users through email. Connect the forgot-password page to the backend, handle invalid requests and email failures safely, and add tests. Don't commit or push.

Date: 10-21-2026
Prompt: Let's finish Story 2 Tasks 4 and 5. Implement the password reset endpoint and connect it to the frontend so users can securely update their passwords through the emailed link. Make sure expired or previously used links are rejected, add any missing tests, and run the relevant checks. Don't commit or push.

Date: 10-22-2026
Prompt: Let's implement Story 8 Tasks 1, 2, and 4. Add functionality for invited users to view trip details before accepting an invitation and suggest changes to the itinerary. Store suggestions in the database, create the necessary backend endpoints, and add the frontend interface. Make sure invited users cannot directly modify the trip and add appropriate tests. Don't commit or push.

Date: 10-22-2026
Prompt: Continue Story 8 Task 3. Add a notification badge on the trip details page showing the number of pending suggestions. Allow trip owners to view the suggestions and their details while keeping them hidden from other participants. Run the relevant tests and checks. Don't commit or push.

Date: 10-22-2026
Prompt: Fix two bugs found while testing Story 8. Invited users are incorrectly seeing a login error when trying to view a trip, and the invitation banner and Suggest Change button disappear when switching tabs. Fix the permission handling and make sure invitation controls remain visible when navigating between tabs or opening the trip directly. Add regression tests and run the relevant checks.

Date: 10-22-2026
Prompt: Let's implement Story 9 Task 2. Add database support and backend endpoints for participants to submit and manage their availability for a trip, including preferred date ranges. Make sure users can only modify their own availability. Also update the participants section to display the trip owner first with an Owner label. Add tests and run the relevant checks. Don't commit or push.

Date: 10-22-2026
Prompt: Continue Story 9 Tasks 1 and 3. Create an Availability tab where trip owners and participants can add, edit, and remove available date ranges. Display everyone's availability, highlight overlapping dates and preferred ranges, and connect the page to the backend. Add appropriate validation and run the tests and frontend checks. Don't commit or push.

Date: 11-02-2026
Prompt: Fix the login page so entering an incorrect password displays an appropriate invalid credentials message instead of a generic error. Check how the frontend handles authentication responses, preserve normal login functionality, and add regression tests for successful and unsuccessful logins.

Date: 11-02-2026
Prompt: Let's implement Story 4 and Story 37 Tasks 1 and 2. Add a friends list visibility setting with Everyone, Friends, and Nobody options. Store the setting in the database, update the profile API, and add a dropdown to the existing privacy settings page. Include tests for updating and saving the setting. Don't commit or push.

Date: 11-02-2026
Prompt: Continue Story 4 and Story 37 Task 3. Add backend endpoints for viewing another user's wishlist, past trips, and friends list. Enforce the existing profile privacy setting and the new friends list visibility preference, allowing users to access only information they have permission to see. Add tests for different privacy settings and user relationships.

Date: 11-02-2026
Prompt: Continue Story 4 and Story 37 Task 4. Add Wishlist, Past Trips, and Friends List sections to user profiles, using the new backend endpoints and displaying appropriate messages when information is private or unavailable. Also add an Add Friend button that opens the friends page with the selected username already entered. Run the relevant tests and frontend checks.

Date: 11-02-2026
Prompt: Let's implement Story 48, Bug Reporting. Create a database model and backend endpoints for users to submit bug reports, with access restricted to authorized developers when viewing submitted reports. Add a bug reporting page with a description field, character counter, and submission confirmation, along with a navigation link. Include validation, permissions, and tests. Don't commit or push.

Date: 11-04-2026
Prompt: Fix a permissions bug found in Story 20's pull request where owners cannot unarchive or delete their archived personal trips. Preserve the intended restrictions for organization trips while restoring the correct permissions for personal trip owners. Add regression tests and run the backend test suite.

Date: 11-04-2026
Prompt: Fix the authentication issue on the organization pages where logged-in users are incorrectly asked to log in again. Update the affected frontend requests to include authentication credentials, check other organization pages for the same issue, and run the frontend checks. Don't modify unrelated backend code.

Date: 11-15-2026
Prompt: Implement the database model and backend for Story #11, allowing trip participants to view, add, edit, and delete expenses based on their permissions. Calculate total expenses and remaining budget, validate expense amounts, and add backend tests.

Date: 11-15-2026
Prompt: Implement over-budget detection for Story #11. Trigger a notification when total expenses exceed the trip budget, prevent duplicate notifications, and add tests for changes to expenses and budgets.

Date: 11-15-2026
Prompt: Create an Expenses tab where users can view and manage trip expenses, see their remaining budget, and receive an over-budget warning. Include predefined expense categories with a custom category option. Only allow the trip owner to change the budget.

Date: 11-20-2026
Prompt: Connect the over-budget notification functionality to the existing notification system. Notify the trip owner and accepted participants, excluding the user who triggered the notification, and add tests to verify the correct recipients.

Date: 11-22-2026
Prompt: Implement notifications for Stories #40 and #41 when users receive friend requests, trip invitations, organization invitations, or shared itineraries. Reuse the existing notification system and add tests for each notification type.

Date: 11-22-2026
Prompt: Add notifications when a participant creates, edits, or deletes an activity in a shared itinerary. Notify the other accepted participants and trip owner, and make sure unsuccessful or unchanged activities do not generate notifications.

Date: 11-29-2026
Prompt: Fix the issue where participants with editing permissions cannot update trip details because the frontend always sends the budget field. Only send the budget when the trip owner changes it, and add regression tests.

Date: 11-29-2026
Prompt: Implement the database and backend functionality for Story #43, allowing users to choose between in-app notifications, email notifications, or both. Default to in-app notifications and validate preference updates through the existing profile endpoints.

Date: 11-29-2026
Prompt: Update the existing notification system to deliver notifications based on each user's preferences. Reuse the existing email delivery functionality and only send notification emails after the database transaction succeeds.

Date: 11-29-2026
Prompt: Add a notification preferences section to the profile page with radio buttons for in-app notifications, email notifications, or both. Display the user's registered email address, save their selection, and write tests covering preference updates and notification delivery.

Date: 12-03-2026
Prompt: Restore the validation that prevents trip owners from inviting or adding themselves as participants. Prevent invitations to existing trip participants, add frontend validation, and restore the regression tests.

Date: 12-03-2026
Prompt: Fix mention notifications so users who select email-only notifications do not receive in-app notifications or unread notification badges. Prevent duplicate notifications and emails, and add tests for all three notification preferences.

Date: 12-03-2026
Prompt: Fix the issue where sharing an itinerary through a direct or group message does not generate a notification. Verify conversation membership, respect notification preferences, exclude the sender, and prevent duplicate notifications.

Date: 12-03-2026
Prompt: Fix the friends API request so it uses the configured backend URL instead of a relative URL. This should allow the friends list to load correctly when creating group chats on the deployed application.

Date: 12-03-2026
Prompt: Fix profile updates so changing messaging privacy does not prevent other profile settings from being saved. Add regression tests to verify that messaging restrictions are correctly updated when privacy settings change or a user is unblocked.

Date: 12-04-2026
Prompt: Display the logged-in username in the navigation bar, add a message button to the friends list, and make friends' usernames and profile pictures clickable. Fix friend removal and ensure messaging access is restored after re-friending when privacy settings allow it.

Date: 12-09-2026
Prompt: Fix the notification center so the newest notifications appear at the top. Preserve existing notification functionality and add a test to verify the ordering.

Date: 12-09-2026
Prompt: Allow the Demo Fill button to be enabled in production through an environment variable while keeping it disabled by default. Also improve the confirmation button label in the activity overlap warning modal without changing its functionality.
