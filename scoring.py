"""Estimated score (300-900). Weights are our own assumption, not the CIBIL formula."""


def factors(utilization, missed, enquiries):
    # (weight, rating from 0 to 1, advice)
    return [
        (0.50, max(0, 1 - missed / 6), "Make payments on time and set payment reminders."),
        (0.35, 1.0 if utilization <= 30 else max(0, (100 - utilization) / 70),
         "Try to reduce your credit utilization towards 30%."),
        (0.15, max(0, 1 - enquiries / 6), "Avoid unnecessary credit applications."),
    ]


def estimate(utilization, missed, enquiries):
    return round(300 + 600 * sum(w * r for w, r, _ in factors(utilization, missed, enquiries)))


def tips(utilization, missed, enquiries):
    weak = sorted((f for f in factors(utilization, missed, enquiries) if f[1] < 1),
                  key=lambda f: f[0] * (1 - f[1]), reverse=True)
    result = [f"{text} (up to +{round(600 * w * (1 - r))} points)" for w, r, text in weak]
    return result or ["Continue maintaining responsible credit habits."]
