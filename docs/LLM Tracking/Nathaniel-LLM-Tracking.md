Date: 09-27-2026
Prompt: How should we handle package versions and dependencies beween windows and mac? Help me build a test repo skeleton and fix WSL2, Python, and nvm install problems. how do I fix a WSL2 HCS_E_HYPERV_NOT_INSTALLED error

Date: 09-29-2026
Prompt: Help me set up our repo with uv, ruff, interrogate, pre-commit, and GitHub Actions CI, debug the CI failures, and write the README and CONTRIBUTING guide.  

Date: 10-01-2026
Prompt: How do I set up React Router with layout components, a CSS color variable file, and the folder structure for our frontend?

Date: 10-03-2026
Prompt: Help me turn our class diagram into database tables, then set up React Router navigation and debug our react-bootstrap navbar

Date: 10-03-2026
Prompt: give me documentation for react router and css styling

Date: 10-04-2026
Prompt: How do I pull, rebase, and force-push safely? Help me troubleshoot Docker Desktop and style the navbar and login page

Date: 10-06-2026
Prompt: Help me fix a CI unused-import failure and help build the shared login and signup pages, and plan the itinerary view’s data flow.

Date: 10-10-2026
Prompt: Why does the story-5-edit-trip branch have duplicate commits, and how do I clean them up and prevent them?

Date: 10-10-2026
Prompt: Why is Postgres rejecting my credentials when the connection succeeds and is this npm audit warning on my laptop something to worry about?

Date: 10-13-2026
Prompt: Help me build the itinerary view and an ActivityCard component, set up TypeScript types and CSS Modules, connect the auth endpoints to the frontend.

Date: 10-14-2026
Prompt: Help me implement activity create/edit, time-conflict detection, activity notes, and build the profile page and avatar menu

Date: 10-15-2026
Prompt: Help me build an upcoming-trips section for the homepage, fix CSS layout and conditional rendering bugs, explain Docker/psql commands, and propose a CSS restructure.

Date: 10-19-2026
Prompt: Is there a better way to fix broken imports after restructuring the pages folder than adding more ../?

Date: 10-24-2026
Prompt: right now is trip owner the only person getting the list? Am I correct in saying the associative tables should be using user id fks?

Date: 10-24-2026
Prompt: how do I add relationshps to the models

Date: 10-24-2026
Prompt: how do I make sure my models aren't broken

Date: 10-24-2026
Prompt: question, is this better design? I know normalization is good for organization but are there performance downsides?

Date: 10-24-2026
Prompt: which methods do I still need to update in the trips route?

Date: 10-25-2026
Prompt: are there any bugs in these updates

Date: 10-25-2026
Prompt: how do I test everything working? do i just go through the app

Date: 10-25-2026
Prompt: how do I fix the test cases? which ones are broken

Date: 10-25-2026
Prompt: Do I need to worry about these migrations warnings?

Date: 10-25-2026
Prompt: How do I make this migration backfill?

Date: 10-25-2026
Prompt: what should I test in the app flow to make sure everythings working

Date: 10-25-2026
Prompt: should I leave the trip population for another pr?

Date: 10-31-2026
Prompt: Why is this db downgrade not working?

Date: 10-31-2026
Prompt: What lines do I need to look at to update with the new schema

Date: 10-31-2026
Prompt: give me time parsing utils

Date: 11-01-2026
Prompt: Show me the insertion_position helper for placing new activities by time within a day, and how to call it from the create and update activity routes

Date: 11-01-2026
Prompt: Should I show each activity’s position on the activity card temporarily for testing the ordering?

Date: 11-01-2026
Prompt: Why am I getting “column users.dm_privacy does not exist” after rebasing onto main and changing my migration’s down_revision?

Date: 11-01-2026
Prompt: Review my activity routes after adding insertion_position to create and update. What’s wrong with the date-change repositioning and the GET ordering?

Date: 11-01-2026
Prompt: Why do all my activity cards show position 0?

Date: 11-01-2026
Prompt: Is position tracked across the whole trip or per day, and what happens if an activity is moved to a different day?

Date: 11-01-2026
Prompt: What do I still need to finish on the backend for the custom activity order story before building the drag-and-drop UI?

Date: 11-01-2026
Prompt: What should the reorder endpoint for saving one day’s activity order look like?

Date: 11-01-2026
Prompt: How do I build the drag-and-drop UI for reordering activities within a day using dnd-kit?

Date: 11-01-2026
Prompt: Should the frontend API call functions go in a folder outside of server and client?

Date: 11-01-2026
Prompt: Where does the useMemo call go in the itinerary page, and what does useMemo do?

Date: 11-01-2026
Prompt: Review my ItineraryPage after adding day grouping and handle_reorder. What do I need to change to use DayActivityList?

Date: 11-01-2026
Prompt: Why is Vite showing “http proxy error: /api/auth/login ECONNREFUSED”?

Date: 11-01-2026
Prompt: Restyle the activity cards to be smaller and not square, with the drag handle inside the card

Date: 11-01-2026
Prompt: To avoid migration problems after rebasing, should I downgrade before changing my migration’s down_revision?

Date: 11-01-2026
Prompt: What do I need to be looking to test for

Date: 11-01-2026
Prompt: What libraries can I use for map integration?

Date: 11-01-2026
Prompt: give me test data and the basic html for the activity map

Date: 11-01-2026
Prompt: How do I stop this warning from building? is the map import too big?

Date: 11-01-2026
Prompt: Write the PR description for the organization migration fix

Date: 11-02-2026
Prompt: How should I get started on the map for activity locations story?

Date: 11-02-2026
Prompt: How do I add test activities with coordinates and render the ActivityMap on the itinerary page?

Date: 11-02-2026
Prompt: Should the Activity type’s start_time and end_time be optional or string | null?

Date: 11-02-2026
Prompt: How should activity locations be converted to map pins so pins update when a location changes or an activity is deleted?

Date: 11-02-2026
Prompt: Why did the frontend work before changing start_time to string | null, and how do I fix the resulting type errors in ActivityForm?

Date: 11-02-2026
Prompt: What does the Vite “some chunks are larger than 500 kB” warning mean after adding Leaflet?

Date: 11-03-2026
Prompt: Should I rebase my map branch on main before adding the activity coordinates migration, and what should I work on next?

Date: 11-03-2026
Prompt: What should the geocoding utility look like, and how do I use it in the activity routes?

Date: 11-03-2026
Prompt: Review the activity routes after adding geocoding. Why doesn’t updating the location re-geocode?

Date: 11-03-2026
Prompt: How do I connect the activity map to real coordinates from the backend?

Date: 11-03-2026
Prompt: Why does loading the itinerary fail with “column activities.latitude does not exist”?

Date: 11-03-2026
Prompt: How can I let users pick a location from search results instead of auto-geocoding whatever they type?

Date: 11-03-2026
Prompt: Where should parse_coordinates go, and what does the update route’s location handling look like with the location picker?

Date: 11-03-2026
Prompt: Update ActivityForm to use the LocationPicker component

Date: 11-03-2026
Prompt: Why isn’t the location search returning results?

Date: 11-03-2026
Prompt: Can the location search show matches while typing, and is it worth adding now?

Date: 11-03-2026
Prompt: give me a check_migrations file

Date: 11-03-2026
Prompt: what tests do I need that I am missing from this story

Date: 11-15-2026
Prompt: How should I revise the task table since the grader said I don’t have a frontend task?

Date: 11-15-2026
Prompt: Stream Chat asks whether the app is Development or Production. Should we use separate Stream apps for local dev and deployment, and should each teammate have their own?

Date: 11-15-2026
Prompt: Update the chat token route to use the login_required decorator from auth_utils.py, which sets g.current_user.

Date: 11-15-2026
Prompt: How do I restrict Stream’s messaging channel permissions so only the backend can create DMs or change members, and make it reproducible for every teammate’s Stream app?

Date: 11-15-2026
Prompt: Using our UserBlock and FriendRequest models and the existing can_send_message function in utils/privacy.py, write a Flask endpoint that starts a direct conversation while enforcing dm_privacy and blocking rules.

Date: 11-15-2026
Prompt: Given our block and unblock routes in blocks.py, how do I freeze a user’s existing Stream DM when they are blocked and unfreeze it on unblock?

Date: 11-15-2026
Prompt: Write a useChatClient React hook and a Messages page with a conversation list, message history, live updates, and a frozen-conversation state, without an auth context in the app.

Date: 11-15-2026
Prompt: Should the Messages link go in the crowded navbar or the avatar menu, and how do I add it as an icon?

Date: 11-15-2026
Prompt: Blocking a user returns 201 but the DM isn’t frozen. Help me debug set_dm_frozen with Flask CLI commands that show and toggle a DM’s frozen state.

Date: 11-15-2026
Prompt: pytest fails with KeyError: ‘STREAM_API_KEY’ when importing chat.py. Make the Stream client lazy so the app and tests run without Stream keys.

Date: 11-15-2026
Prompt: Write a reusable MessageButton component, add it to UserProfilePage next to Add Friend and Block, and add the user id to the GET /api/users/<username> response.

Date: 11-15-2026
Prompt: Write pytest tests for the chat token, DM endpoint, and block freezing in the same style as our test_trips.py and conftest.py fixtures, with Stream mocked out.

Date: 11-15-2026
Prompt: Stream Chat asks whether the app is Development or Production. Should we use separate Stream apps for local dev and deployment, and should each teammate have their own?
 
Date: 11-15-2026
Prompt: Update the chat token route to use the login_required decorator from auth_utils.py, which sets g.current_user.
 
Date: 11-15-2026
Prompt: How do I restrict Stream’s messaging channel permissions so only the backend can create DMs or change members, and make it reproducible for every teammate’s Stream app?
 
Date: 11-15-2026
Prompt: Using our UserBlock and FriendRequest models and the existing can_send_message function in utils/privacy.py, write a Flask endpoint that starts a direct conversation while enforcing dm_privacy and blocking rules.
 
Date: 11-15-2026
Prompt: Given our block and unblock routes in blocks.py, how do I freeze a user’s existing Stream DM when they are blocked and unfreeze it on unblock?
 
Date: 11-15-2026
Prompt: Write a useChatClient React hook and a Messages page with a conversation list, message history, live updates, and a frozen-conversation state, without an auth context in the app.
 
Date: 11-15-2026
Prompt: Should the Messages link go in the crowded navbar or the avatar menu, and how do I add it as an icon?
 
Date: 11-15-2026
Prompt: Blocking a user returns 201 but the DM isn’t frozen. Help me debug set_dm_frozen with Flask CLI commands that show and toggle a DM’s frozen state.
 
Date: 11-15-2026
Prompt: pytest fails with KeyError: ‘STREAM_API_KEY’ when importing chat.py. Make the Stream client lazy so the app and tests run without Stream keys.
 
Date: 11-15-2026
Prompt: Write a reusable MessageButton component, add it to UserProfilePage next to Add Friend and Block, and add the user id to the GET /api/users/<username> response.
 
Date: 11-15-2026
Prompt: Write pytest tests for the chat token, DM endpoint, and block freezing in the same style as our test_trips.py and conftest.py fixtures, with Stream mocked out.
 
Date: 11-19-2026
Prompt: Why is npm throwing EJSONPARSE on client/package.json, and why does flask db downgrade fail with "Ambiguous walk" after the merge migration?
 
Date: 11-22-2026
Prompt: Should I polish 36a's UI or start 36b group chats first? Help me add a Stream group channel type to setup-permissions
 
Date: 11-22-2026
Prompt: Help me show group chats on the Messages page, build a NewGroupForm, and fix /api/friends so it returns user ids.
 
Date: 11-22-2026
Prompt: How should leaving a group chat work when the owner leaves or the last member leaves?

Date: 12-02-2026
Prompt: Why does the is_public migration fail on existing data and give an "ambiguous walk" on downgrade, and how do I fix the branch after merging the other PR?
 
Date: 12-02-2026
Prompt: Why does editing a trip return 403, and how do I only send owner-only fields when they actually change?
 
Date: 12-03-2026
Prompt: Help me finish 36b: renaming groups, owner-only add/remove members, leaving with ownership handoff, sharing trips into chats, and test_chat_groups.py.
 
Date: 12-03-2026
Prompt: Help me build 36c: unread badges, an app-wide ChatProvider, @mention suggestions, mention notifications, and clickable notifications that open the chat at the message.
 
Date: 12-03-2026
Prompt: Why is the notifications table missing, why do my new endpoints return 404/500, and why do relative /api calls fail in deployment?
 
Date: 12-03-2026
Prompt: Help me fix DM freezing, add links to notifications (#42), and add room moderator assignment and message deletion (#27).
 
Date: 12-09-2026
Prompt: Restyle the Messages chat list to match our mockup using our Avatar component and plain stream-chat.
 
Date: 12-09-2026
Prompt: Rewrite ActivityForm with a CSS module, add demo-fill buttons for the trip and activity forms, and check the trip form for bugs.
