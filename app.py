import streamlit as st
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# --- KONFIGURASI HALAMAN ---
st.set_page_config(layout="wide", page_title="Manajemen Tugas Teknisi")

# --- MAPPING DATA (STATUS -> GROUP) ---
STATUS_MAPPING = {
    "ANTRIAN PROGRES": "OGP", "PI SORE": "FOLLOW UP BESOK", "FAKTOR ALAM": "KENDALA LAIN",
    "MATI LISTRIK": "KENDALA LAIN", "SISTEM": "KENDALA LAIN", "BATAL": "KENDALA PELANGGAN",
    "ATK": "KENDALA PELANGGAN", "INDIKASI CABUT PASANG": "KENDALA PELANGGAN",
    "DOUBLE INPUT": "KENDALA PELANGGAN", "GANTI PAKET": "KENDALA PELANGGAN",
    "RUMAH KOSONG": "KENDALA PELANGGAN", "BEDA SEGMENT": "KENDALA PELANGGAN",
    "PENDING PELANGGAN": "KENDALA PELANGGAN", "KENDALA MATERIAL/NTE": "KENDALA PELANGGAN",
    "TANAM TIANG": "KENDALA PELANGGAN", "PENDING HI": "KENDALA TEKNIS",
    "REVOKE": "KENDALA PELANGGAN", "ODP FULL": "TERPASANG", "ODP JAUH": "KENDALA TEKNIS",
    "KENDALA JALUR/RUTE TARIKAN": "KENDALA TEKNIS", "ODP LOSS": "KENDALA TEKNIS",
    "ODP RETI": "KENDALA TEKNIS", "SALAH TAGGING": "KENDALA TEKNIS", "LIMITASI ONU": "KENDALA TEKNIS",
    "CROSSING JALAN": "KENDALA TEKNIS", "NO ODP": "KENDALA TEKNIS", "REVOKE DONE": "KENDALA TEKNIS",
    "ODP RUSAK": "KENDALA TEKNIS", "REVOKE MIA": "KENDALA TEKNIS", "ASSIGN H+": "TERPASANG",
    "SURVEY MIA": "OGP", "ACTCOMP": "OGP", "OKE TARIK": "TERPASANG", "COMPLETE PS": "TERPASANG",
    "LANJUT MYTECH": "TERPASANG", "VALCOMP": "TERPASANG", "TARIKAN > JAM 18": "TERPASANG",
    "PROSES PELURUSAN": "TERPASANG", "TERPASANG ORBIT": "TERPASANG", "OK SURVEY": "TERPASANG",
    "NOK": "ORBIT", "LANJUT INPUT": "OGP"
}

LIST_TEKNISI = [
    "AKMAL AZAMI - DWI FIRMANSYAH", "ALAN MAULANA - NUR BESTOW YOUNGERS LAIYAN", "ANDRYANSYAH SAPUTRA",
    "ARI FITRIANSYAH - SYEKHUL AKHYAR", "ARJULI - REVALDO", "JIMIANSYAH - SOLO", "FERRY SEPTIAN - RATNO",
    "JODI SUPRIYADI", "RONALDO APRILINI - DAYU WIJAYA", "BLM ASSIGN", "FIRDAN IRAWAN - HADO MUANTO",
    "NURDIN ISMAIL - MUHAMMAD HIDAYAT", "SUGIANTO - ALDIANSYAH", "JURIAN - ADRIAN",
    "TEGAR PRAYOGI - DIKY FEBRIANSAH", "RENDI RIFALDO - TINO"
]

DISPLAY_COLS = [
    "WONUM", "STO", "SCORDERNO", "PACKAGE_NAME", "SERVICENUM", "CUSTOMER_NAME", 
    "CUSTOMER_ADDRESS", "NO_HP", "TGL_MANJA", "ODP_NAME", "TGL_PI_AWAL", 
    "MANJA", "GROUP", "STATUS", "TEKNISI"
]

# --- KONEKSI GOOGLE SHEETS (MODE CLOUD) ---
@st.cache_resource
def connect_google_sheet():
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    
    # MENGAMBIL KUNCI DARI ST.SECRETS (Bukan file json lokal)
    # Ini penting agar aman saat deploy di cloud
    creds_dict = dict(st.secrets["gcp_service_account"])
    creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
    
    client = gspread.authorize(creds)
    
    # GANTI DENGAN NAMA FILE GOOGLE SHEET ANDA
    sheet_name = "NAMA_FILE_GOOGLE_SHEET_ANDA" 
    
    try:
        sheet = client.open(sheet_name).sheet1
        return sheet
    except Exception as e:
        st.error(f"Gagal koneksi ke Sheet '{sheet_name}'. Pastikan nama file benar dan bot sudah di-invite sebagai Editor.")
        st.stop()

def load_data():
    sheet = connect_google_sheet()
    data = sheet.get_all_records()
    df = pd.DataFrame(data)
    # Pastikan data kosong ditangani
    if df.empty:
        return pd.DataFrame(columns=DISPLAY_COLS)
        
    df['GROUP'] = df['STATUS'].map(STATUS_MAPPING).fillna(df['GROUP'])
    return df

def update_data(row_index, col_name, new_value):
    sheet = connect_google_sheet()
    col_index = sheet.find(col_name).col
    sheet.update_cell(row_index + 2, col_index, new_value)

# --- LOGIN SYSTEM ---
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
    st.session_state['role'] = None
    st.session_state['username'] = None

def login():
    st.title("Login Task Management")
    c1, c2, c3 = st.columns([1,2,1])
    with c2:
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        
        if st.button("Login"):
            # Setup Password sederhana (Sebaiknya gunakan secrets juga untuk ini nanti)
            if username == "admin" and password == "admin123":
                st.session_state['logged_in'] = True
                st.session_state['role'] = "admin"
                st.session_state['username'] = "admin"
                st.rerun()
            elif username in LIST_TEKNISI and password == "user123":
                st.session_state['logged_in'] = True
                st.session_state['role'] = "user"
                st.session_state['username'] = username
                st.rerun()
            else:
                st.error("Login Gagal")

# --- POPUP DETAIL (DIALOG) ---
@st.dialog("Update Task")
def show_detail_popup(row_data, original_index):
    st.write(f"**WONUM:** {row_data['WONUM']}")
    st.write(f"**Alamat:** {row_data['CUSTOMER_ADDRESS']}")
    
    col1, col2 = st.columns(2)
    with col1:
        # Menangani teknisi yang tidak ada di list
        curr_tek = row_data['TEKNISI']
        idx_tek = LIST_TEKNISI.index(curr_tek) if curr_tek in LIST_TEKNISI else 0
        new_teknisi = st.selectbox("Teknisi", LIST_TEKNISI, index=idx_tek)
    with col2:
        curr_stat = row_data['STATUS']
        idx_stat = list(STATUS_MAPPING.keys()).index(curr_stat) if curr_stat in STATUS_MAPPING else 0
        new_status = st.selectbox("Status", list(STATUS_MAPPING.keys()), index=idx_stat)
    
    new_group = STATUS_MAPPING.get(new_status, "OGP")
    st.info(f"Group baru: **{new_group}**")

    if st.button("Simpan"):
        try:
            update_data(original_index, "STATUS", new_status)
            update_data(original_index, "GROUP", new_group)
            update_data(original_index, "TEKNISI", new_teknisi)
            st.success("Berhasil!")
            st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")

# --- MAIN APP ---
def main_dashboard():
    with st.sidebar:
        st.write(f"User: **{st.session_state['username']}**")
        if st.button("Logout"):
            st.session_state['logged_in'] = False
            st.rerun()
    
    df = load_data()
    
    if st.session_state['role'] == 'user':
        df_display = df[df['TEKNISI'] == st.session_state['username']]
    else:
        df_display = df

    st.title("Dashboard Monitoring")

    # PIVOT
    if not df_display.empty:
        pivot = pd.pivot_table(df_display, index='TEKNISI', columns='GROUP', values='WONUM', aggfunc='count', fill_value=0)
        st.dataframe(pivot, use_container_width=True)
        
        # FILTER & LIST
        st.markdown("---")
        c1, c2 = st.columns(2)
        with c1:
            if st.session_state['role'] == 'admin':
                sel_tek = st.selectbox("Filter Teknisi", ["Semua"] + list(df['TEKNISI'].unique()))
            else:
                sel_tek = st.session_state['username']
        with c2:
            sel_grp = st.selectbox("Filter Group", ["Semua"] + list(df['GROUP'].unique()))

        # Filter Logic
        mask = pd.Series([True] * len(df_display))
        if st.session_state['role'] == 'admin' and sel_tek != "Semua":
            mask = mask & (df_display['TEKNISI'] == sel_tek)
        if sel_grp != "Semua":
            mask = mask & (df_display['GROUP'] == sel_grp)
            
        filtered = df_display[mask]

        for idx, row in filtered.iterrows():
            with st.expander(f"{row['WONUM']} - {row['STATUS']}"):
                st.table(pd.DataFrame([row[DISPLAY_COLS]]).T)
                if st.button("Edit", key=f"btn_{idx}"):
                    show_detail_popup(row, idx)

if __name__ == "__main__":
    if st.session_state['logged_in']:
        main_dashboard()
    else:
        login()
