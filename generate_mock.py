import pandas as pd
import random
from datetime import datetime, timedelta

def generate_mock_data():
    banks = ["HDFC", "SBI", "ICICI", "AXIS"]
    remarks_pool = ["TRANSFER TO XYZ", "ATM WDL", "POS SWIPE", "MICRO ATM", "HOLD REVERSAL", "CHEQUE CLEARING"]
    
    data = []
    base_date = datetime.now() - timedelta(days=30)
    
    for i in range(50):
        layer = random.choice([1, 2, 3, 4])
        amount = round(random.uniform(100, 50000), 2)
        disputed_amount = amount if random.random() > 0.5 else 0
        dest_acc = f"ACC{random.randint(1000, 1050)}"
        bank = random.choice(banks)
        ifsc = f"{bank}0001234"
        remark = random.choice(remarks_pool)
        
        # Layer 4 mostly cashout
        if layer == 4:
            remark = random.choice(["ATM WDL", "POS SWIPE"])
            
        data.append({
            "txn_date": (base_date + timedelta(days=random.randint(0, 10), hours=random.randint(0, 23))).strftime("%Y-%m-%d"),
            "amount": amount,
            "disputed_amount": disputed_amount,
            "bank_name": bank,
            "ifsc": ifsc,
            "layer": layer,
            "dest_account": dest_acc,
            "remarks": remark
        })
        
    df = pd.DataFrame(data)
    
    import os
    os.makedirs("sample_data", exist_ok=True)
    df.to_csv("sample_data/sample_bank_data.csv", index=False)
    print("Mock data generated at sample_data/sample_bank_data.csv")

if __name__ == "__main__":
    generate_mock_data()
