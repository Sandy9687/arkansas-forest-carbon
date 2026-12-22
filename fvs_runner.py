"""Run one FIA stand through the FVS Southern variant (SN) for one management scenario.

Kept in its own module so the notebook can run stands in parallel worker processes:
the FVS library keeps its state in global memory, so each process gets its own copy.
"""
from pathlib import Path
import os
import tempfile

import pandas as pd

YEARS = 10          # years per FVS cycle
CYCLES = 11         # carbon is reported at the start of each cycle: 11 cycles give years 0 to 100


def f10(*vals):
    """FVS keyword fields are 10 characters wide, starting at column 11."""
    return ''.join(f'{str(v):>10}' for v in vals)


# Management prescriptions. Cycle numbers count from 1 = the inventory year.
SCENARIOS = {
    'growth_only': '',
    # Common-practice style baseline: every 20 years remove 90% of trees 12 in. DBH and larger.
    'baseline': ''.join(f'THINDBH   {f10(c, 12, 999, 0.9, 0, 0, 0)}\n' for c in (1, 3, 5, 7, 9)),
    # Extended rotation: two light harvests from above that leave 90 sq ft/ac of basal area.
    'extended': ''.join(f'THINABA   {f10(c, 90, 1, 0, 999, 0, 999)}\n' for c in (3, 7)),
}


def keyfile(stand_id, db_path, mgmt):
    return (
        f"STDIDENT\n{stand_id}\n"
        "DATABASE\nDSNIN\n" + str(db_path) + "\n"
        "StandSQL\nSELECT * FROM FVS_StandInit WHERE Stand_ID = '%StandID%'\nEndSQL\n"
        "TreeSQL\nSELECT * FROM FVS_TreeInit WHERE Stand_ID = '%StandID%'\nEndSQL\nEND\n"
        f"TIMEINT   {f10(0, YEARS)}\nNUMCYCLE  {f10(CYCLES)}\n"
        + mgmt +
        # Fire and Fuels Extension carbon reports: Jenkins biomass equations, US tons per acre
        f"FMIN\nCARBREPT\nCARBCUT\nCARBCALC  {f10(1, 0)}\nEND\n"
        f"DATABASE\nSUMMARY   {f10(2)}\nCARBREDB  {f10(2)}\nEND\nPROCESS\nSTOP\n"
    )


_FVS = None


def run_stand(job):
    """job = (stand_id, scenario, db_path). Returns one row per reporting year."""
    global _FVS
    import fvs_runtime
    from fvs2py import FVS
    stand_id, scen, db_path = job
    work = Path(tempfile.gettempdir()) / f'fvs_work_{os.getpid()}'
    work.mkdir(exist_ok=True)
    key = work / f'{scen}.key'
    key.write_text(keyfile(stand_id, db_path, SCENARIOS[scen]))
    if _FVS is None:
        _FVS = FVS(lib_path=fvs_runtime.library_path('sn'), memory_tables=True)
    cwd = os.getcwd()
    os.chdir(work)
    try:
        _FVS.load_keyfile(str(key))
        _FVS.run()
        tabs = _FVS.table_names
        err = []
        if 'FVS_Error' in tabs:
            err = [m.strip() for m in _FVS.get_table('FVS_Error').Message if 'ERROR' in m]
        if 'FVS_Carbon' not in tabs:
            return {'stand_id': stand_id, 'scenario': scen, 'error': '; '.join(err) or 'no carbon table'}
        c = _FVS.get_table('FVS_Carbon')[['Year', 'Aboveground_Total_Live', 'Belowground_Live',
                                           'Total_Stand_Carbon', 'Total_Removed_Carbon']]
        h = _FVS.get_table('FVS_Hrv_Carbon')[['Year', 'Merch_Carbon_Stored']]
        s = _FVS.get_table('FVS_Summary2')
        s = s.drop_duplicates('Year', keep='first')[['Year', 'Age', 'BA', 'Tpa']]   # first row per year = before any harvest
        out = c.merge(h, on='Year', how='left').merge(s, on='Year', how='left')
        out.insert(0, 'scenario', scen)
        out.insert(0, 'stand_id', stand_id)
        return {'rows': out.to_dict('records'), 'error': '; '.join(err)}
    finally:
        os.chdir(cwd)

