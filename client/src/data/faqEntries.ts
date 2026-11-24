import type { FaqEntry } from "@/types/Faq";

// All FAQ content lives here.
// To add a question, add one more object to this list.
export const faqEntries: FaqEntry[] = [
    {
        id: "account-signup",
        category: "Getting started",
        question: "How do I create an account?",
        answer: "Select Sign Up on the landing page, then enter your name, a username, your email, and a password. After you sign up you can log in with either your username or your email.",
    },
    {
        id: "account-reset-password",
        category: "Getting started",
        question: "I forgot my password. How do I reset it?",
        answer: "On the login page, select Forgot Password and enter your email. We will send you a reset link. Open the link and choose a new password. If the email does not arrive, check your spam folder and make sure you used the email you signed up with.",
    },
    {
        id: "account-profile",
        category: "Getting started",
        question: "How do I edit my profile?",
        answer: "Open Profile from the navigation bar. There you can change your display name, biography, and profile picture, and manage your travel wish-list.",
    },
    {
        id: "account-private",
        category: "Getting started",
        question: "What is the difference between a public and a private profile?",
        answer: "Anyone can view a public profile. If your profile is private, other users see only a message that the profile is private. You can change this in your profile settings at any time.",
    },
    {
        id: "account-delete",
        category: "Getting started",
        question: "How do I delete my account?",
        answer: "Open Profile and select Delete Account. Deleting your account removes your profile and your data, so it cannot be undone.",
    },
    {
        id: "trips-create",
        category: "Trips",
        question: "How do I create a trip?",
        answer: "Open Trips from the navigation bar and select the button to create a new trip. Enter a title, start date, and end date. A budget is optional. The trip then appears under Current Trips.",
    },
    {
        id: "trips-itinerary",
        category: "Trips",
        question: "How do I add activities to a trip itinerary?",
        answer: "Open the trip and go to its Itinerary tab. Select the option to add an activity, then fill in the details and save. You can edit or remove an activity from the same tab later.",
    },
    {
        id: "trips-invite",
        category: "Trips",
        question: "How do I invite friends to my trip?",
        answer: "Open the trip and use the Invite option to search for a user. They receive an invitation and can accept it from their Invitations page. Once they accept, they become a participant in your trip.",
    },
    {
        id: "trips-availability",
        category: "Trips",
        question: "How do I find dates that work for everyone?",
        answer: "Open the trip's Availability tab. Each participant enters the dates they are free under My Availability. Group Availability then shows the overlapping dates that work for everyone.",
    },
    {
        id: "trips-archive",
        category: "Trips",
        question: "How do I archive a trip, and can I get it back?",
        answer: "On the Trips page, select Archive Trip on the trip you want to hide. Archived trips are read-only and are listed under Archived Trips. Select Unarchive Trip to move it back to your current trips.",
    },
    {
        id: "trips-cannot-edit",
        category: "Trips",
        question: "Why can't I edit a trip?",
        answer: "Only the trip owner can always edit a trip. Participants can edit only if the owner allows it. Archived trips cannot be edited until they are unarchived.",
    },
    {
        id: "social-find-users",
        category: "Friends and messaging",
        question: "How do I find and add friends?",
        answer: "Select Find Users in the navigation bar and search by name or username. Open a profile and select Add Friend. The other person will see your request and can accept it from the Friends page.",
    },
    {
        id: "social-message",
        category: "Friends and messaging",
        question: "How do I message another user?",
        answer: "Open a user's profile and select Message, or open Messages from the navigation bar to see your conversations.",
    },
    {
        id: "social-block",
        category: "Friends and messaging",
        question: "How do I block someone?",
        answer: "Open the user's profile and select Block. A blocked user cannot send you messages. Select Unblock on the same profile to undo it.",
    },
    {
        id: "social-notifications",
        category: "Friends and messaging",
        question: "Where can I see my notifications?",
        answer: "Select Notifications in the navigation bar. From there you can read, mark as read, or delete your notifications.",
    },
    {
        id: "orgs-what",
        category: "Organizations",
        question: "What is an organization?",
        answer: "An organization is a group, such as a club, a family, or a travel agency, that plans trips together. Organizations have an owner, organizers, and members, plus their own member list and trips.",
    },
    {
        id: "orgs-create",
        category: "Organizations",
        question: "How do I create an organization?",
        answer: "Open My Organizations and select the button to create a new organization. Enter a title and description, choose an organization type, and decide whether people must request to join. You can also set a member limit.",
    },
    {
        id: "orgs-join",
        category: "Organizations",
        question: "How do I join an organization?",
        answer: "Select Discover Organizations to browse and search public organizations by name. Join one directly, or send a join request if it requires approval. You can also accept an invitation from your Invitations page.",
    },
    {
        id: "orgs-roles",
        category: "Organizations",
        question: "What can owners, organizers, and members do?",
        answer: "The owner manages the whole organization, including archiving it. Organizers can invite people, review join requests, and manage the organization's trips. Members can view the organization and its trips.",
    },
    {
        id: "orgs-announcements",
        category: "Organizations",
        question: "How do I post an announcement to my organization?",
        answer: "Open the organization's main page. Owners and organizers can post, edit, and delete announcements there. All members can read them.",
    },
    {
        id: "orgs-full",
        category: "Organizations",
        question: "Why can't anyone else join my organization?",
        answer: "Your organization may have reached its member limit. Edit the organization to raise the limit. An archived organization is read-only and cannot accept new members.",
    },
    {
        id: "help-bug",
        category: "Troubleshooting",
        question: "I found a bug. How do I report it?",
        answer: "Select Report a Bug in the navigation bar, describe what happened, and submit the form. Include the page you were on and what you clicked so we can reproduce the problem.",
    },
    {
        id: "help-login",
        category: "Troubleshooting",
        question: "I cannot log in. What should I check?",
        answer: "Make sure your username or email is typed correctly. Neither is case-sensitive, but your password is. If you still cannot log in, use Forgot Password to reset it.",
    },
    {
        id: "help-missing-data",
        category: "Troubleshooting",
        question: "A page is empty or shows an error. What should I do?",
        answer: "Refresh the page first. If you were logged out, log in again and retry. If the problem continues, use Report a Bug and tell us which page it happened on.",
    },
    {
        id: "help-no-invites",
        category: "Troubleshooting",
        question: "I was invited, but I cannot find the invitation.",
        answer: "Select Invitations in the navigation bar. Trip invitations and organization invitations are both listed there. Ask the sender to check that they invited the right username.",
    },
];