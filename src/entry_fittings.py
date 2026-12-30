"""Small entrance assemblies. Dimensions describe the model in metres."""

from exterior_features import tube


def soffit(edge, surfaces, left, right, reach, head):
    """Recessed slats and a folded drip trim behind the outer face."""
    finish = surfaces["soffit"]
    edge.bar(finish, left, right, head + 0.026, head + 0.069, reach - 0.061, reach)
    for i in range(1, int((right - left) / 0.41)):
        x = left + 0.41 * i
        edge.bar(
            finish, x - 0.014, x + 0.014, head + 0.034, head + 0.061, 0, reach - 0.064
        )


def stair_rails(edge, surfaces, left, right, rise, steps, tread):
    """Land each post on the tread below the sloping rail."""
    if steps < 2 or right - left < 2.35:
        return
    finish = surfaces["hardware"]
    for x in (left + 0.48, right - 0.48):

        def point(i, height, along=x):
            return edge.point(
                along, (steps - i) * rise / steps + height, (i + 0.5) * tread
            )

        for i in range(steps):
            if i % 3 and i != steps - 1:
                continue
            tube(finish, [point(i, 0), point(i, 0.9)], 0.022)
            tube(finish, [point(i, 0), point(i, 0.045)], 0.063)
        for h, radius in ((0.9, 0.027), (0.48, 0.017)):
            tube(finish, [point(0, h), point(steps - 1, h)], radius)
