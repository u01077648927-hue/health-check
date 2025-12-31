import streamlit as st
import pandas as pd
from datetime import datetime
from streamlit_gsheets import GSheetsConnection

# -----------------------------------------------------------------------------
# [외부용] 의료기관 자율 점검 입력 시스템 (보안 버전)
# 주의: 이 코드는 조회 기능이 빠져 있어 안전합니다.
# -----------------------------------------------------------------------------

st.set_page_config(page_title="의료기관 자율점검", page_icon="🏥")

# 구글 시트 연결
conn = st.connection("gsheets", type=GSheetsConnection)

st.title("🏥 의료기관 자율점검표 제출")
st.info("본 시스템은 의료기관 자율점검 결과 제출용입니다. 입력하신 정보는 관할 보건소로 즉시 전송됩니다.")
st.markdown("---")

# 1. 기본 정보 입력
with st.container():
    st.subheader("1. 의료기관 정보")
    col1, col2 = st.columns(2)
    with col1:
        org_name = st.text_input("의료기관명 (필수)", placeholder="예: 행복한의원")
        rep_name = st.text_input("대표자 성명")
    with col2:
        phone = st.text_input("전화번호")
        address = st.text_input("소재지")
    
    inspection_date = st.date_input("점검 실시일", datetime.today())

# 2. 점검 항목 (Section 별로 구분)
st.subheader("2. 자율 점검 리스트")
st.warning("비적정 사항이 있을 경우, 하단 종합의견에 사유를 기재해 주세요.")

checklists = {
    "1. 일반사항": ["무면허 의료행위 여부", "진료기록부 보존 여부", "게시물(권리/의무 등) 게시 여부"],
    "2. 의약품/감염관리": ["유효기간 경과 의약품 사용 여부", "일회용 주사기 재사용 여부", "멸균 소독 준수 여부"],
    "3. 기타 법적사항": ["세탁물 처리 기준 준수 여부", "진단용 방사선 장치 신고 여부"]
}

inspection_data = {}
has_inappropriate = False

for section, questions in checklists.items():
    with st.expander(section, expanded=True):
        for q in questions:
            # 항목별 라디오 버튼 (기본값 없음)
            ans = st.radio(q, ["적정", "비적정", "해당없음"], index=None, horizontal=True, key=q)
            inspection_data[q] = ans
            if ans == "비적정": has_inappropriate = True

# 3. 제출 버튼
st.markdown("---")
final_opinion = st.text_area("종합 의견 (특이사항)", placeholder="위반 사항이 있거나 문의사항이 있으면 적어주세요.")

if st.button("📤 점검 결과 제출하기", type="primary", use_container_width=True):
    # 유효성 검사
    if not org_name:
        st.error("🚨 '의료기관명'은 필수 입력 사항입니다.")
    elif None in inspection_data.values():
        st.error("🚨 체크하지 않은 항목이 있습니다. 모든 항목을 선택해주세요.")
    else:
        # 데이터 패키징
        row_data = {
            "점검일자": inspection_date.strftime("%Y-%m-%d"),
            "의료기관명": org_name,
            "대표자": rep_name,
            "소재지": address,
            "전화번호": phone,
            "최종결과": "부적합" if has_inappropriate else "적합",
            "종합의견": final_opinion,
            "제출일시": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        row_data.update(inspection_data)
        
        # 구글 시트 전송 로직
        try:
            # 20개의 컬럼을 읽어온다고 가정 (넉넉하게 잡음)
            existing_data = conn.read(worksheet="시트1", usecols=list(range(20)), ttl=0)
            existing_data = existing_data.dropna(how="all")
            
            updated_df = pd.concat([existing_data, pd.DataFrame([row_data])], ignore_index=True)
            
            conn.update(worksheet="시트1", data=updated_df)
            
            st.success("✅ 제출이 완료되었습니다! 협조해 주셔서 감사합니다.")
            st.balloons()
            
        except Exception as e:
            st.error(f"전송 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.")