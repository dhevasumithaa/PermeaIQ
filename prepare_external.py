"""AID 624339 preparation. Called by Stage 01; no model fitting or label inference."""
from pampa import *

RAW_NAME = 'AID_624339_datatable.csv'
SOURCE = 'https://pubchem.ncbi.nlm.nih.gov/bioassay/624339'


def prepare_pubchem_external():
    primary_hash = filehash(DATA/'input dataset.csv')
    if (RUN/'data_manifest.json').exists():
        assert read_json('data_manifest.json')['primary_sha256'] == primary_hash, 'Primary input changed: rerun Stages 01–08'
    c = pd.read_csv(RUN/'primary_curated.csv')
    raw_path = DATA / RAW_NAME
    raw = pd.read_csv(raw_path, dtype=str)
    meta = raw.set_index('PUBCHEM_RESULT_TAG')
    assert 'pH 7.4' in meta.loc['RESULT_DESCR', 'PAMPA'], 'Unexpected PAMPA endpoint'
    assert meta.loc['RESULT_UNIT', 'PAMPA'].strip() == '10-6 cm/s', 'Unexpected permeability unit'
    d = raw[raw.PUBCHEM_RESULT_TAG.str.fullmatch(r'\d+', na=False)].copy()
    assert not d.empty and d.PUBCHEM_RESULT_TAG.is_unique
    d['SMILES'] = d.PUBCHEM_EXT_DATASOURCE_SMILES
    value = pd.to_numeric(d.PAMPA, errors='coerce')
    q = d.PAMPA_Qualifier.fillna('').str.strip()
    acn = d['20% ACN added'].fillna('').str.strip().str.upper()
    assert acn.isin(['', 'T']).all(), 'Unknown solvent flag'
    # Exact, upper-bound and lower-bound data are assigned only if the class is certain.
    valid = value.notna() & np.isfinite(value) & (value >= 0) & d.SMILES.notna() & d.SMILES.str.strip().ne('')
    high = valid & ((q.isin(['', '=']) & (value > 100)) | ((q == '>') & (value >= 100)))
    lowmod = valid & ((q.isin(['', '=']) & (value <= 100)) | ((q == '<') & (value <= 100)))
    d['Y'] = pd.Series(pd.NA, index=d.index, dtype='Int64')
    d.loc[high, 'Y'] = 0
    d.loc[lowmod, 'Y'] = 1
    d['Decision'] = np.where(d.Y.isna(), 'unassignable_label', np.where(acn.eq('T'), 'excluded_20_percent_ACN', 'eligible'))
    # Preserve all assignable rows in the original two-column input format.
    # The solvent, qualifier and eligibility audit is kept separately.
    labeled = d.loc[d.Y.notna(), ['SMILES', 'Y']].copy()
    labeled.to_csv(DATA/'external_validation.csv', index=False)
    d.to_csv(RUN/'external_preparation_rows.csv', index=False)
    e = d.loc[d.Decision.eq('eligible')].copy().rename(columns={'Y':'Y_original'})
    e['Y_original'] = e.Y_original.astype(int)
    e,bad = curate_table(e,'SMILES')
    bad.to_csv(RUN/'external_invalid.csv', index=False)
    e[e.InChIKey.duplicated(keep=False)].to_csv(RUN/'external_duplicates.csv', index=False)
    conflicts = e.groupby('InChIKey').Y_original.nunique()
    e = e[~e.InChIKey.isin(conflicts[conflicts>1].index)].drop_duplicates('InChIKey').copy()
    # Compare to EVERY raw primary structure (including N/F and conflicting records).
    primary = pd.read_csv(DATA/'input dataset.csv', skiprows=[1,2])
    p,pbad = curate_table(primary,'PUBCHEM_EXT_DATASOURCE_SMILES')
    blocks = set(p.InChIKey.str.split('-').str[0])
    overlap = e.InChIKey.str.split('-').str[0].isin(blocks)
    e.loc[overlap].to_csv(RUN/'external_overlap_removed.csv', index=False)
    kept = e.loc[~overlap].copy()
    kept.to_csv(RUN/'external_measurement_audit.csv', index=False)
    # The feature table must never contain assay measurements or metadata as predictors.
    e = kept[['InChIKey','SMILES','Y_original']].reset_index(drop=True)
    e['Scaffold'] = e.SMILES.map(scaffold)
    assert set(e.Y_original.unique()) == {0,1}, 'Both classes required for external scoring'
    e.to_csv(RUN/'external_curated.csv', index=False)
    counts = {'raw_assay_rows':len(d), 'labeled_rows':len(labeled), 'unassignable_rows':int(d.Y.isna().sum()),
              'excluded_ACN':int(acn.eq('T').sum()), 'invalid_structures':len(bad),
              'overlap_removed':int(overlap.sum()), 'external_n':len(e),
              'class_counts':{str(k):int(v) for k,v in e.Y_original.value_counts().items()}}
    audit = {'encoding':'high_is_0','evidence':'PubChem AID 624339 CSV RESULT_DESCR and RESULT_UNIT: measured PAMPA at pH 7.4 in 10^-6 cm/s; labels derived from primary assay cutoff (>100 high=0; <=100 low/moderate=1), respecting qualifiers. PubChem activity labels ignored.',
             'source':SOURCE,'raw_file':RAW_NAME,'raw_sha256':filehash(raw_path),
             'processed_sha256':filehash(DATA/'external_validation.csv'), 'curated_sha256':filehash(RUN/'external_curated.csv'),
             'primary_sha256':primary_hash, 'primary_curated_sha256':filehash(RUN/'primary_curated.csv'),
             'policy':'Exclude 20% ACN treated compounds; remove full primary connectivity overlap; no tuning on external data.', **counts}
    write_json(audit,'external_label_preparation.json')
    write_json({'primary_sha256':primary_hash,'external_sha256':audit['processed_sha256'],'external_raw_sha256':audit['raw_sha256'],
                'primary_n':len(c),'external_n':len(e),'label_definition':'0=High; 1=Low/Moderate','external_source':SOURCE},'data_manifest.json')
    print(json.dumps(counts, indent=2)); return e
