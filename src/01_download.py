# downloads all the raw files we need (ustat + istat)
# run once, it skips files that are already there
# NOTE: crime xlsx and OMI rent data are downloaded by hand (see README)

import os
import zipfile
import requests

RAW = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')

USTAT = 'https://dati-ustat.mur.gov.it/dataset'
FILES = {
    'ustat/atenei.csv': USTAT + '/bed0c71e-9f86-4a0f-a266-963b6f7bbbd2/resource/820aefe6-0662-4656-84ec-d8859a2a3b7e/download/01_atenei.csv',
    'ustat/offerta_formativa.csv': USTAT + '/bed0c71e-9f86-4a0f-a266-963b6f7bbbd2/resource/c0e63906-7190-4568-892b-0cf399f56071/download/03_offertaformativa-corsidilaurea_2010-2025.csv',
    'ustat/iscritti_ateneo.csv': USTAT + '/3dd9ca7f-9cc9-4a1a-915c-e569b181dbd5/resource/32d26e28-a0b5-45f3-9152-6072164f3e63/download/02_iscrittixateneo.csv',
    'ustat/iscritti_internaz_ateneo.csv': USTAT + '/3dd9ca7f-9cc9-4a1a-915c-e569b181dbd5/resource/27ba8d3b-9a54-4a75-8798-2010bc7c205a/download/10_iscrittiinternazionalixateneo.csv',
    'ustat/contribuzione_media_2025.csv': USTAT + '/efb04926-7ff7-43ed-900c-11738f4f7231/resource/12f6dcbe-54a6-4738-9d0c-3fc0d749dee6/download/2025_atenei_contribuzione_media.csv',
    'ustat/dsu_interventi_2025.csv': USTAT + '/b89d46ba-1b59-4a45-9165-5b09df42a884/resource/2e57c680-e871-474f-8bb9-2eec44dcfee2/download/2025_dsu_interventi_rett25062026.csv',
    'ustat/dsu_spesa_2025.csv': USTAT + '/b89d46ba-1b59-4a45-9165-5b09df42a884/resource/03e1eb94-9bb6-49f6-a50a-0f25a0e140ee/download/2025_dsu_spesa_rett25062026.csv',
    'ustat/dsu_alloggi_comune_2025.csv': USTAT + '/b89d46ba-1b59-4a45-9165-5b09df42a884/resource/bb4c7a89-ba45-4c1d-9a1d-f21613057760/download/2025_dsu_alloggi_comune.csv',
    'istat/POSAS_2025_it_Province.zip': 'https://demo.istat.it/data/posas/POSAS_2025_it_Province.zip',
    'istat/POSAS_2025_it_Comuni.zip': 'https://demo.istat.it/data/posas/POSAS_2025_it_Comuni.zip',
    'istat/elenco_comuni.csv': 'https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv',
    'istat/istat_spatial_price_index_2022.xlsx': 'https://www.istat.it/wp-content/uploads/2024/10/Tabelle-e-grafici.xlsx',
}


def download(path, url):
    full = os.path.join(RAW, path)
    if os.path.exists(full):
        print('already have', path)
        return
    os.makedirs(os.path.dirname(full), exist_ok=True)
    r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=120)
    r.raise_for_status()
    with open(full, 'wb') as f:
        f.write(r.content)
    print('downloaded', path, len(r.content) // 1024, 'KB')

    # istat files come zipped
    if full.endswith('.zip'):
        zipfile.ZipFile(full).extractall(os.path.dirname(full))


if __name__ == '__main__':
    for p, u in FILES.items():
        download(p, u)
