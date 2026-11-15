"""Notification stubs for in-app alerts (Story #40+41).

Each function is called at the correct business-logic moment.
Bodies are intentionally empty until the Notification model and
delivery infrastructure are implemented in Story #40+41.
"""


def notify_over_budget(trip_id: int, triggered_by_user_id: int) -> None:
    """Fire when cumulative expenses first exceed the trip budget.

    TODO Story #40+41: query TripParticipant for the trip, create a
    Notification row for each member except triggered_by_user_id, and
    deliver via the in-app notification system.

    Parameters
    ----------
    trip_id :
        ID of the trip that crossed the budget threshold.
    triggered_by_user_id :
        The user whose action caused the transition; they should not
        receive a notification for their own action.
    """
