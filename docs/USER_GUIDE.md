# MediChain AI — User Guide (Plain-English Walkthrough)

Welcome to **MediChain AI**, a hospital medicine supply management platform built to prevent stockouts and avoid wasting medicines that are close to expiring.

---

## Quick 5-Step Overview

Click **How It Works** at the top of any screen at any time to reopen this quick guide.

1. **Track What You Have (`Medicine Inventory`)**
   - View every medicine batch on hand, how many units are usable vs. already reserved for an approved transfer, and when each batch expires.
   - Click **Add Batch** to receive new stock, **Record Usage** when wards dispense medicine (oldest usable stock is deducted first), or **Import CSV** / **Export CSV** for spreadsheets.
   - Check the **Stock Movement History** tab for a complete audit trail of every receipt, dispensing event, adjustment, or transfer.

2. **See What May Run Out (`Shortage Predictions`)**
   - Select your hospital and medicine to view upcoming demand forecasts (7-day, 14-day, and 30-day horizons) and estimated days of supply left.
   - Plain-English explanations show daily consumption rate, safety buffer, and confidence level.

3. **Prevent Expiry Waste (`Expiry Watchlist`)**
   - Filter batches expiring within **7 days**, **30 days**, **60 days**, or **Already Expired**.
   - Click any row to see whether the batch can be used first in your hospital, safely shared with another hospital, or must be quarantined because it is already expired.

4. **Share Surplus Safely (`Transfer Medicine` & `Transfers`)**
   - **Transfer Medicine** pairs hospitals that can safely share extra stock (always keeping a 7-day emergency buffer) with hospitals running low.
   - Track every delivery in **Transfers**:
     - **Waiting for approval** &rarr; Request submitted.
     - **Approved** &rarr; Stock is reserved at the sending hospital so it cannot be promised twice.
     - **In transit** &rarr; Stock has been dispatched and deducted from the sending hospital.
     - **Delivered / Partially delivered** &rarr; Receiving hospital confirms how many good, damaged, or missing units arrived.

5. **Plan Purchases & Test Emergencies (`Recommended Purchases` & `What-If Simulator`)**
   - Compare **Scenario A (Buy from Supplier)** vs. **Scenario B (Transfer Surplus First + Buy Remainder)** before drafting a purchase order.
   - Use **What-If Simulator** to test sudden demand spikes or supplier delays — simulations run on an isolated copy and **never modify live hospital inventory**.
