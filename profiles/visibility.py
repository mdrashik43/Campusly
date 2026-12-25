from .models import Profile


def university_allows(a, b) -> bool:
    """Same university, or BOTH students chose to be visible to all universities."""
    if not a.university_id or not b.university_id:
        return False
    if a.university_id == b.university_id:
        return True
    return Profile.objects.filter(
        user__in=[a, b], visibility=Profile.Visibility.ALL_UNIVERSITIES
    ).count() == 2
