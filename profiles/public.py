def public_profile(profile) -> dict:
    """The ONLY shape in which another student's profile may leave the server.
    No email, no date of birth, no user id. The university name is included
    because this shape is only ever used after a reveal or a match."""
    university = profile.user.university
    return {
        "display_name": profile.display_name,
        "age": profile.age,
        "gender": profile.gender,
        "looking_for": profile.looking_for,
        "bio": profile.bio,
        "department": profile.department,
        "batch": profile.batch,
        "university": (university.short_name or university.name) if university else "",
        "photos": [
            {"id": ph.pk, "url": f"/api/profiles/photos/{ph.pk}/"} for ph in profile.photos.all()
        ],
    }
