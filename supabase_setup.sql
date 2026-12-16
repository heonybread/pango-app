-- =====================================================================
-- PANGO (Streamlit Cloud + Supabase) 데이터베이스 초기 설정 SQL
-- Supabase 대시보드 > SQL Editor > New query 에 붙여넣고 Run 을 누르세요.
-- =====================================================================

CREATE TABLE IF NOT EXISTS public.pango_store (
    doc_key TEXT PRIMARY KEY,
    data JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- updated_at 자동 갱신 트리거
CREATE OR REPLACE FUNCTION public.set_pango_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_pango_store_updated_at ON public.pango_store;
CREATE TRIGGER trg_pango_store_updated_at
BEFORE UPDATE ON public.pango_store
FOR EACH ROW
EXECUTE FUNCTION public.set_pango_updated_at();

-- 보안 설정: RLS 활성화 (외부 공개 anon 접근 차단 · 서버용 service_role 키만 접근 허용)
ALTER TABLE public.pango_store ENABLE ROW LEVEL SECURITY;

-- service_role 권한 부여 (읽기/쓰기/수정/삭제)
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL ON TABLE public.pango_store TO service_role;
