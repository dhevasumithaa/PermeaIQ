import streamlit as st
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Draw
from screening import predict_table
st.set_page_config(page_title='PAMPA pH 7.4 predictor',layout='wide')
st.title('PAMPA pH 7.4 permeability predictor')
st.caption('Research tool only. High versus Low/Moderate experimental PAMPA permeability; not a clinical or oral-bioavailability prediction.')
smiles=st.text_input('Single compound SMILES')
upload=st.file_uploader('Or upload a CSV with a SMILES column',type='csv')
if st.button('Predict'):
    try:
        if upload is None and not smiles.strip(): raise ValueError('Enter a SMILES or upload a CSV.')
        raw=pd.read_csv(upload) if upload is not None else pd.DataFrame({'SMILES':[smiles]})
        result,bad=predict_table(raw)
        if len(result):
            st.dataframe(result); st.download_button('Download predictions',result.to_csv(index=False),'pampa_predictions.csv')
            if len(result)==1: st.image(Draw.MolToImage(Chem.MolFromSmiles(result.SMILES.iloc[0])),caption='Standardized molecule')
        if len(bad): st.warning(f'{len(bad)} invalid structures were not predicted'); st.dataframe(bad)
    except Exception as e: st.error(str(e))
