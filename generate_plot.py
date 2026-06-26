import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Set style
sns.set_theme(style="whitegrid")
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.size'] = 11

# Load data
df = pd.read_csv('/home/kadmin/my/lessions/langchain/langchain-academy/data-analysis-deep-agent/sales_data.csv')

# Convert Date to datetime and format it
df['Date'] = pd.to_datetime(df['Date'])
df['Date_Str'] = df['Date'].dt.strftime('%b %d')

# Create subplots
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

# Colors
colors = ["#4A90E2", "#2ECC71", "#F5A623"] # Blue, Emerald, Amber

# Subplot 1: Total Revenue and Units by Product (aggregate)
product_summary = df.groupby('Product').agg({'Units Sold': 'sum', 'Revenue': 'sum'}).reset_index()

bars1 = ax1.bar(product_summary['Product'], product_summary['Revenue'], color=colors[:len(product_summary)], width=0.5, edgecolor='#7f8c8d', alpha=0.9)
ax1.set_title('Total Revenue & Volume by Product', fontsize=14, fontweight='bold', pad=15)
ax1.set_ylabel('Revenue ($)', fontsize=12)
ax1.set_ylim(0, max(product_summary['Revenue']) * 1.15)
ax1.set_xlabel('Product', fontsize=12)

# Add value labels on top of the bars
for bar, units in zip(bars1, product_summary['Units Sold']):
    height = bar.get_height()
    ax1.annotate(f'${height:,.0f}\n({units} units)',
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),  # 3 points vertical offset
                textcoords="offset points",
                ha='center', va='bottom', fontsize=11, fontweight='semibold')

# Subplot 2: Daily Sales Revenue Trend (Stacked Bar)
pivot_df = df.pivot(index='Date_Str', columns='Product', values='Revenue').fillna(0)
# Reindex pivot_df to make sure it's in order of dates
pivot_df = pivot_df.reindex(df['Date_Str'].unique())

pivot_df.plot(kind='bar', stacked=True, ax=ax2, color=colors[:len(pivot_df.columns)], edgecolor='#7f8c8d', alpha=0.9, width=0.5)
ax2.set_title('Daily Revenue Breakdown by Product', fontsize=14, fontweight='bold', pad=15)
ax2.set_xlabel('Date', fontsize=12)
ax2.set_ylabel('Revenue ($)', fontsize=12)
ax2.set_xticklabels(pivot_df.index, rotation=0)

# Add value labels inside/on top of stacked bars
for i, (idx, row) in enumerate(pivot_df.iterrows()):
    cumulative_height = 0
    for idx_col, (col, color) in enumerate(zip(pivot_df.columns, colors)):
        val = row[col]
        if val > 0:
            # Place label in the middle of each bar segment
            ax2.annotate(f'${val:.0f}',
                        xy=(i, cumulative_height + val/2),
                        ha='center', va='center', color='white', fontweight='bold', fontsize=9)
            cumulative_height += val
    # Total on top of the stacked bar
    if cumulative_height > 0:
        ax2.annotate(f'${cumulative_height:,.0f}',
                    xy=(i, cumulative_height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=11, fontweight='semibold')

ax2.set_ylim(0, pivot_df.sum(axis=1).max() * 1.15)
ax2.legend(title='Product', loc='upper right')

# Global adjustments
plt.suptitle('Product Sales & Revenue Performance Analysis', fontsize=18, fontweight='bold', y=1.02)
plt.tight_layout()

# Save the plot
plot_path = '/home/kadmin/my/lessions/langchain/langchain-academy/data-analysis-deep-agent/sales_analysis.png'
plt.savefig(plot_path, dpi=300, bbox_inches='tight')
print(f"Plot saved successfully to {plot_path}")
