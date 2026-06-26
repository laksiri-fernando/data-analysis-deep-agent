import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Load the data
df = pd.read_csv('sales_data.csv')
print("Data overview:")
print(df)

# Parse date
df['Date'] = pd.to_datetime(df['Date'])

# Aggregations
product_summary = df.groupby('Product').agg(
    total_units_sold=('Units Sold', 'sum'),
    total_revenue=('Revenue', 'sum')
).reset_index()

product_summary['avg_unit_price'] = product_summary['total_revenue'] / product_summary['total_units_sold']

print("\nProduct Summary:")
print(product_summary)

total_revenue = df['Revenue'].sum()
total_units = df['Units Sold'].sum()
print(f"\nTotal Revenue: ${total_revenue}")
print(f"Total Units Sold: {total_units}")

# Create a beautiful plot
# We will use subplots: 1 row, 2 columns
sns.set_theme(style="whitegrid")
fig, axes = plt.subplots(1, 2, figsize=(14, 6), dpi=300)

# Colors
colors = ['#4c72b0', '#55a868', '#c44e52']

# Subplot 1: Bar chart of Revenue by Product with Units Sold labels
bar_plot = sns.barplot(
    data=product_summary, 
    x='Product', 
    y='total_revenue', 
    ax=axes[0], 
    palette='viridis',
    hue='Product',
    legend=False
)
axes[0].set_title('Total Revenue & Units Sold by Product', fontsize=14, fontweight='bold', pad=15)
axes[0].set_xlabel('Product', fontsize=12, labelpad=10)
axes[0].set_ylabel('Total Revenue ($)', fontsize=12, labelpad=10)

# Annotating bars with revenue and units sold
for i, p in enumerate(bar_plot.patches):
    height = p.get_height()
    units = product_summary.loc[i, 'total_units_sold']
    # Text on top of the bars
    axes[0].text(
        p.get_x() + p.get_width() / 2.,
        height + 10,
        f"${int(height):,}\n({units} units)",
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight='bold',
        color='#333333'
    )

# Subplot 2: Daily Revenue Trend
sns.lineplot(
    data=df,
    x='Date',
    y='Revenue',
    ax=axes[1],
    marker='o',
    markersize=8,
    linewidth=2.5,
    color='#1f77b4'
)

# Format dates on x-axis
axes[1].set_xticks(df['Date'])
axes[1].set_xticklabels(df['Date'].dt.strftime('%b %d'), rotation=15)

axes[1].set_title('Daily Revenue Trend (Aug 1 - Aug 5)', fontsize=14, fontweight='bold', pad=15)
axes[1].set_xlabel('Date', fontsize=12, labelpad=10)
axes[1].set_ylabel('Revenue ($)', fontsize=12, labelpad=10)

# Annotate line plot points with revenue and product name
for i, row in df.iterrows():
    axes[1].annotate(
        f"${row['Revenue']}\n({row['Product']})",
        (row['Date'], row['Revenue']),
        textcoords="offset points",
        xytext=(0,10),
        ha='center',
        fontsize=9,
        fontweight='semibold'
    )

# Adjust layout
plt.tight_layout()

# Save the plot
plot_path = 'sales_analysis.png'
plt.savefig(plot_path, dpi=300, bbox_inches='tight')
print(f"\nPlot saved successfully to {plot_path}")
