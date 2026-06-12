from pydantic import BaseModel, Field
from typing import Optional

class KeyFacts(BaseModel):
    project_name: Optional[str] = Field(default="Sandalwood Cave Forest", description="Name of the real estate project")
    location: Optional[str] = Field(default="Wayanad, Kerala", description="Location of the project")
    unit_type: Optional[str] = Field(default="Cave Cottage", description="Type of housing unit being sold. If not mentioned, default to 'Cave Cottage'")
    offer_price: Optional[str] = Field(description="The selling price of a unit (e.g., '₹95 Lakhs'). Put 'Not specified' if missing.")
    base_investment_value: Optional[str] = Field(description="The base investment value for calculations. Put 'Not specified' if missing.")
    trees_per_unit: Optional[int] = Field(description="Number of sandalwood trees per unit")
    maturity_timeline: Optional[str] = Field(description="Years until sandalwood trees mature (e.g., '10-15 years'). Put 'Not specified' if missing.")
    projected_value_per_tree: Optional[str] = Field(description="Expected monetary value per tree at maturity. Put 'Not specified' if missing.")
    total_projected_sandalwood_return: Optional[str] = Field(description="Total expected return from all trees at maturity. Put 'Not specified' if missing.")
    service_charge_percentage: Optional[str] = Field(description="Percentage taken as management/service charge. Put 'Not specified' if missing.")
    nightly_rental_rate: Optional[str] = Field(description="Expected nightly rental rate for eco-tourism. Put 'Not specified' if missing.")
    expected_monthly_occupancy: Optional[str] = Field(description="Expected number of booked days per month. Put 'Not specified' if missing.")
    projected_monthly_revenue: Optional[str] = Field(description="Expected monthly gross revenue from rentals. Put 'Not specified' if missing.")
    monthly_expenses: Optional[str] = Field(description="Total estimated monthly expenses. Put 'Not specified' if missing.")
    sales_phone: Optional[str] = Field(description="Sales contact phone number. Put 'Not specified' if missing.")
    sales_address: Optional[str] = Field(description="Physical sales office address. Put 'Not specified' if missing.")
