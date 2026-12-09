"""Run the whole pipeline in order:  python run_all.py"""
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
for step in ["01_generate_sample_data.py", "02_clean_validate.py",
             "03_load_sqlite.py", "04_excel_and_preview.py"]:
    print(f"\n>>> Running {step}")
    runpy.run_path(str(HERE / "scripts" / step), run_name="__main__")
print("\nDone. Open the 'output' folder. Next: follow powerbi/BUILD_STEPS.md in Power BI Desktop.")
