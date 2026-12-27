/*
 * Structurizr DSL — Kişisel Finans Otomasyon Ajanı
 * Tek modelden C1, C2 ve C3 görünümleri. Render: ADR-0015.
 */
workspace "Kisisel Finans Otomasyon Ajani" "Clean Architecture ile ekstre isleme hatti" {

    model {
        kullanici = person "Kullanici" "Harcamalarini izlemek isteyen banka musterisi"
        banka = softwareSystem "Banka" "Ekstre dosyasi uretir (CSV, PDF). Sistem BANKAYA BAGLANMAZ; dosyayi kullanici indirir." {
            tags "Dis Sistem"
        }
        llm = softwareSystem "Yerel LLM servisi" "Ollama, localhost:11434" {
            tags "Dis Sistem"
        }

        ajan = softwareSystem "Kisisel Finans Otomasyon Ajani" "Ekstreleri okur, siniflandirir, butceye gore raporlar" {

            web = container "Web sunucusu" "Tek surec, WSGI" "Python 3.12" {

                # --- arayuz ---
                izleyici  = component "KlasorIzleyici" "Observer oznesi: 'su dosya hazir' der, okumaz" "arayuz/izleyici"
                sunum     = component "WebUygulamasi" "JSON API, canli yayin, is kuyrugu" "arayuz/web"

                # --- uygulama: use-case ---
                facade    = component "FinansAjani" "Facade: adimlari sirala, birlestirme" "uygulama"
                iceAktar  = component "EkstreyiIceAktar" "Idempotent ice aktarma" "uygulama/kullanim_durumlari"
                siniflan  = component "IslemleriSiniflandir" "Gerceklemeyi TANIMAZ" "uygulama/kullanim_durumlari"
                rapor     = component "ButceRaporuUret" "Donem raporu ve butce" "uygulama/kullanim_durumlari"

                # --- uygulama: portlar ---
                pOkuyucu  = component "EkstreOkuyucu (port)" "Protocol" "uygulama/portlar" { tags "Port" }
                pSinif    = component "Siniflandirici (port)" "Protocol, S1-S10" "uygulama/portlar" { tags "Port" }
                pDepo     = component "IslemDeposu (port)" "Repository" "uygulama/portlar" { tags "Port" }
                pLlm      = component "LlmIstemcisi (port)" "Protocol" "uygulama/portlar" { tags "Port" }

                # --- altyapi: adaptorler ---
                aCsv      = component "CSV okuyucular" "Profil A ve B" "altyapi/okuyucu" { tags "Adaptor" }
                aPdf      = component "PdfEkstreOkuyucu" "Profil C, konumsal" "altyapi/okuyucu" { tags "Adaptor" }
                aKural    = component "KuralTabanliSiniflandirici" "Specification agaci" "altyapi/siniflandirici" { tags "Adaptor" }
                aLlmSinif = component "LlmSiniflandirici" "Kapali sozluk zorlar" "altyapi/siniflandirici" { tags "Adaptor" }
                aMaske    = component "MaskeleyenSiniflandirici" "Decorator, fail-closed" "altyapi/siniflandirici" { tags "Adaptor" }
                aZincir   = component "SiniflandiriciZinciri" "Chain of Responsibility" "altyapi/siniflandirici" { tags "Adaptor" }
                aDepo     = component "SqliteIslemDeposu" "Elle esleyici, ORM yok" "altyapi/depo" { tags "Adaptor" }
                aOllama   = component "OllamaIstemcisi" "urllib, bagimliliksiz" "altyapi/llm" { tags "Adaptor" }

                kok       = component "Konteyner (bilesim koku)" "Her seyi taniyan TEK yer" "kurulum" { tags "Bilesim Koku" }
            }

            db = container "finans.db" "Kullanici basina bir tane: islemler, ekstreler, komut gunlugu" "SQLite" { tags "Veri" }
            klasor = container "Izlenen klasor" "Gelen ekstreler" "Dosya sistemi" { tags "Veri" }
            ayar = container "Yapilandirma" "kurallar.json, markalar.json, odeme-kurallari.json" "JSON" { tags "Veri" }
        }

        # --- C1 / C2 iliskileri ---
        kullanici -> sunum "tarayicidan kullanir"
        kullanici -> klasor "ekstre dosyasi birakir"
        banka -> kullanici "ekstre uretir (kullanici indirir)"
        web -> db "okur/yazar"
        web -> klasor "yoklar (1 sn)"
        web -> ayar "okur"
        web -> llm "MASKELENMIS istem gonderir"

        # --- C3: use-case -> port (ASLA use-case -> adaptor) ---
        sunum -> facade "cagirir"
        izleyici -> facade "bildirir (port uzerinden)"
        facade -> iceAktar "1. adim"
        facade -> siniflan "2. adim"
        facade -> rapor "3. adim"

        iceAktar -> pOkuyucu "kullanir"
        iceAktar -> pDepo "kullanir"
        siniflan -> pSinif "kullanir"
        siniflan -> pDepo "kullanir"
        rapor -> pDepo "kullanir"

        # --- C3: adaptor -> port (gerceklestirme) ---
        aCsv -> pOkuyucu "gerceklestirir"
        aPdf -> pOkuyucu "gerceklestirir"
        aKural -> pSinif "gerceklestirir"
        aLlmSinif -> pSinif "gerceklestirir"
        aMaske -> pSinif "gerceklestirir"
        aZincir -> pSinif "gerceklestirir"
        aDepo -> pDepo "gerceklestirir"
        aOllama -> pLlm "gerceklestirir"
        aLlmSinif -> pLlm "kullanir"
        aOllama -> llm "HTTP/JSON"

        kok -> aZincir "baglar"
        kok -> aDepo "baglar"
        kok -> facade "baglar"
    }

    views {
        systemContext ajan "C1-Baglam" {
            include *
            autolayout tb
        }
        container ajan "C2-Konteyner" {
            include *
            autolayout tb
        }
        component web "C3-Bilesen" {
            include *
            autolayout tb
        }

        styles {
            element "Person"        { shape Person background #08427b color #ffffff }
            element "Software System" { background #1168bd color #ffffff }
            element "Container"     { background #438dd5 color #ffffff }
            element "Component"     { background #85bbf0 color #000000 }
            element "Dis Sistem"    { background #999999 color #ffffff }
            element "Port"          { background #f5deb3 shape Hexagon }
            element "Adaptor"       { background #fce4ec }
            element "Bilesim Koku"  { background #ffe4b5 }
            element "Veri"          { shape Cylinder }
        }
    }
}
