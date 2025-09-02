import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("WAU.csv", dtype=str)


weeks = [col for col in df.columns if col.startswith("w")]

week_users = {}

for week in weeks:
    users = set()
    for cell in df[week].dropna():
        # Split device IDs by spaces or commas
        for u in str(cell).replace(",", " ").split():
            users.add(u.strip())
    week_users[week] = users


metrics = {
    "week": [],
    "WAU": [],
    "new": [],
    "resurrected": [],
    "churned": [],
    "retained": [],
    "quick_ratio": []
}

seen_users = set()

for i in range(len(weeks)):
    week = weeks[i]
    current_users = week_users[week]

    if i == 0:
        new_users = current_users
        resurrected_users = set()
        churned_users = set()
        retained_users = set()
    else:
        prev_users = week_users[weeks[i-1]]

        new_users = {u for u in current_users if u not in seen_users}
        resurrected_users = {u for u in current_users if u in seen_users and u not in prev_users}
        retained_users = current_users & prev_users
        churned_users = prev_users - current_users

    seen_users.update(current_users)

    metrics["week"].append(week)
    metrics["WAU"].append(len(current_users))
    metrics["new"].append(len(new_users))
    metrics["resurrected"].append(len(resurrected_users))
    metrics["churned"].append(len(churned_users))
    metrics["retained"].append(len(retained_users))
    metrics["quick_ratio"].append(
        (len(new_users) + len(resurrected_users)) / len(churned_users)
        if len(churned_users) > 0 else float("inf")
    )

# Convert results to DataFrame
growth_df = pd.DataFrame(metrics)
growth_df.to_csv("growth_accounting.csv", index=False)
print("Growth accounting metrics saved to growth_accounting.csv")


plt.figure(figsize=(16, 8))

# Bars: retained, new, resurrected, churned (negative)
plt.bar(growth_df["week"], growth_df["retained"], label="Retained")
plt.bar(growth_df["week"], growth_df["new"], bottom=growth_df["retained"], label="New")
plt.bar(growth_df["week"], growth_df["resurrected"],
        bottom=growth_df["retained"] + growth_df["new"], label="Resurrected")
plt.bar(growth_df["week"], -growth_df["churned"], label="Churned")

# Line: quick ratio
plt.plot(growth_df["week"], growth_df["quick_ratio"], color="black", marker="o", label="Quick Ratio")
plt.axhline(1, color="red", linestyle="--", label="QR = 1 threshold")

plt.title("Weekly Growth Accounting Chart")
plt.xlabel("Weeks")
plt.ylabel("Users")
plt.legend()
plt.xticks(rotation=90)
plt.tight_layout()
plt.savefig("growth_accounting_chart.png")
plt.show()


with open("growth_insights.txt", "w") as f:
    avg_quick_ratio = growth_df["quick_ratio"].replace(float("inf"), pd.NA).dropna().mean()
    peak_wau = growth_df.loc[growth_df["WAU"].idxmax()]

    f.write("Growth Insights\n")
    f.write("=================\n\n")
    f.write(f"Average Quick Ratio: {avg_quick_ratio:.2f}\n")
    f.write(f"Peak WAU: {peak_wau['WAU']} (in {peak_wau['week']})\n\n")

    if avg_quick_ratio > 1:
        f.write("The business is growing overall (more new+resurrected than churned).\n")
    else:
        f.write("Growth is stagnating (churn outweighs new+resurrected).\n")

    high_churn = growth_df[growth_df["churned"] > growth_df["new"] + growth_df["resurrected"]]
    if not high_churn.empty:
        f.write("\nWeeks with higher churn than acquisition:\n")
        for _, row in high_churn.iterrows():
            f.write(f"- {row['week']}: Churned={row['churned']}, New+Resurrected={row['new']+row['resurrected']}\n")
    else:
        f.write("\nNo weeks where churn exceeded new+resurrected users.\n")

print("growth_insights.txt generated with insights")
