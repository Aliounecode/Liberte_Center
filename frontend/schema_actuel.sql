--
-- PostgreSQL database dump
--

\restrict fdAuJWZcrJ1dvOOd5AvEpl4FbFVjtz0rDjRUL8SZH12mffPvKSkSuP01NacraV2

-- Dumped from database version 16.14
-- Dumped by pg_dump version 16.14

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: recalculer_montant_commande(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.recalculer_montant_commande() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    UPDATE commandes
    SET montant_total = COALESCE((
        SELECT SUM(quantite * prix_unitaire)
        FROM commande_produits
        WHERE id_commande = COALESCE(NEW.id_commande, OLD.id_commande)
    ), 0)
    WHERE id_commande = COALESCE(NEW.id_commande, OLD.id_commande);
    RETURN NULL;
END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


--
-- Name: commande_produits; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.commande_produits (
    id_commande integer NOT NULL,
    id_produit integer NOT NULL,
    quantite integer NOT NULL,
    prix_unitaire numeric(10,2) NOT NULL,
    CONSTRAINT chk_prix_unitaire_positif CHECK ((prix_unitaire >= (0)::numeric)),
    CONSTRAINT chk_quantite_positive CHECK ((quantite > 0))
);


--
-- Name: TABLE commande_produits; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.commande_produits IS 'Lignes de commande : quels produits dans quelle commande, en quelle quantitÃ©';


--
-- Name: commandes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.commandes (
    id_commande integer NOT NULL,
    id_client integer,
    id_vendeur integer NOT NULL,
    date_commande timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    montant_total numeric(10,2) DEFAULT 0 NOT NULL,
    statut character varying(20) DEFAULT 'en_preparation'::character varying NOT NULL,
    mode_paiement character varying(30),
    notes text,
    client_nom character varying(150),
    CONSTRAINT chk_montant_commande_positif CHECK ((montant_total >= (0)::numeric)),
    CONSTRAINT chk_statut_commande CHECK (((statut)::text = ANY ((ARRAY['en_preparation'::character varying, 'prete'::character varying, 'servie'::character varying, 'annulee'::character varying])::text[])))
);


--
-- Name: TABLE commandes; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.commandes IS 'Commandes passÃ©es au restaurant CafÃ© L''Envol';


--
-- Name: COLUMN commandes.id_client; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON COLUMN public.commandes.id_client IS 'Optionnel : un client de passage peut commander sans Ãªtre enregistrÃ©';


--
-- Name: commandes_id_commande_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.commandes_id_commande_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: commandes_id_commande_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.commandes_id_commande_seq OWNED BY public.commandes.id_commande;


--
-- Name: demandes_evenement; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.demandes_evenement (
    id_demande integer NOT NULL,
    id_client integer NOT NULL,
    titre character varying(150) NOT NULL,
    type character varying(50) NOT NULL,
    description text NOT NULL,
    date_souhaitee date NOT NULL,
    date_alternative date,
    heure_debut time without time zone,
    heure_fin time without time zone,
    nb_invites integer NOT NULL,
    budget numeric(12,2),
    besoins text,
    telephone character varying(20) NOT NULL,
    statut character varying(20) DEFAULT 'en_attente'::character varying NOT NULL,
    reponse_direction text,
    montant_propose numeric(12,2),
    id_espace integer,
    id_traiteur integer,
    date_traitement timestamp without time zone,
    date_creation timestamp without time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_demandes_invites CHECK ((nb_invites > 0)),
    CONSTRAINT ck_demandes_statut CHECK (((statut)::text = ANY ((ARRAY['en_attente'::character varying, 'acceptee'::character varying, 'refusee'::character varying, 'annulee'::character varying])::text[])))
);


--
-- Name: demandes_evenement_id_demande_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.demandes_evenement_id_demande_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: demandes_evenement_id_demande_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.demandes_evenement_id_demande_seq OWNED BY public.demandes_evenement.id_demande;


--
-- Name: espaces; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.espaces (
    id_espace integer NOT NULL,
    nom character varying(100) NOT NULL,
    type character varying(50) NOT NULL,
    capacite integer NOT NULL,
    prix_jour numeric(10,2) NOT NULL,
    prix_mois numeric(10,2),
    description text,
    equipements text,
    disponible boolean DEFAULT true NOT NULL,
    photo_url character varying(500),
    date_creation timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    prix_demi_journee numeric(10,2),
    photo_public_id character varying(255),
    CONSTRAINT chk_capacite_positive CHECK ((capacite > 0)),
    CONSTRAINT chk_prix_jour_positif CHECK ((prix_jour >= (0)::numeric))
);


--
-- Name: TABLE espaces; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.espaces IS 'Les espaces de coworking disponibles Ã  LibertÃ© Center';


--
-- Name: espaces_id_espace_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.espaces_id_espace_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: espaces_id_espace_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.espaces_id_espace_seq OWNED BY public.espaces.id_espace;


--
-- Name: evenements; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.evenements (
    id_evenement integer NOT NULL,
    titre character varying(150) NOT NULL,
    type character varying(50) NOT NULL,
    description text,
    date_debut timestamp without time zone NOT NULL,
    date_fin timestamp without time zone NOT NULL,
    lieu character varying(200),
    id_espace integer,
    prix numeric(12,2) DEFAULT '0'::numeric NOT NULL,
    places_max integer,
    modalites text,
    inscription_ouverte boolean DEFAULT true NOT NULL,
    publie boolean DEFAULT true NOT NULL,
    photo_url character varying(500),
    photo_public_id character varying(255),
    id_createur integer,
    date_creation timestamp without time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_evenements_dates CHECK ((date_fin >= date_debut)),
    CONSTRAINT ck_evenements_places CHECK (((places_max IS NULL) OR (places_max > 0)))
);


--
-- Name: evenements_id_evenement_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.evenements_id_evenement_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: evenements_id_evenement_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.evenements_id_evenement_seq OWNED BY public.evenements.id_evenement;


--
-- Name: inscriptions_evenement; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.inscriptions_evenement (
    id_inscription integer NOT NULL,
    id_evenement integer NOT NULL,
    nom character varying(150) NOT NULL,
    telephone character varying(20) NOT NULL,
    email character varying(150),
    nb_places integer DEFAULT 1 NOT NULL,
    message text,
    date_creation timestamp without time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_inscriptions_places CHECK ((nb_places > 0))
);


--
-- Name: inscriptions_evenement_id_inscription_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.inscriptions_evenement_id_inscription_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: inscriptions_evenement_id_inscription_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.inscriptions_evenement_id_inscription_seq OWNED BY public.inscriptions_evenement.id_inscription;


--
-- Name: logs_admin; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.logs_admin (
    id_log integer NOT NULL,
    id_utilisateur integer,
    action character varying(100) NOT NULL,
    cible_type character varying(50),
    cible_id integer,
    details text,
    ip_adresse character varying(45),
    date_action timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: TABLE logs_admin; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.logs_admin IS 'Journal d''audit des actions sensibles effectuÃ©es dans le systÃ¨me';


--
-- Name: logs_admin_id_log_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.logs_admin_id_log_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: logs_admin_id_log_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.logs_admin_id_log_seq OWNED BY public.logs_admin.id_log;


--
-- Name: paiements; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paiements (
    id_paiement integer NOT NULL,
    id_reservation integer NOT NULL,
    montant numeric(10,2) NOT NULL,
    mode_paiement character varying(30) NOT NULL,
    type_paiement character varying(20) NOT NULL,
    statut character varying(20) DEFAULT 'en_attente'::character varying NOT NULL,
    reference character varying(100),
    date_paiement timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    telephone_payeur character varying(20),
    id_verificateur integer,
    date_verification timestamp without time zone,
    motif_rejet text,
    CONSTRAINT chk_mode_paiement CHECK (((mode_paiement)::text = ANY ((ARRAY['wave'::character varying, 'orange_money'::character varying, 'free_money'::character varying, 'especes'::character varying, 'virement'::character varying])::text[]))),
    CONSTRAINT chk_montant_paiement_positif CHECK ((montant > (0)::numeric)),
    CONSTRAINT chk_statut_paiement CHECK (((statut)::text = ANY ((ARRAY['en_attente'::character varying, 'confirme'::character varying, 'echoue'::character varying, 'rembourse'::character varying])::text[]))),
    CONSTRAINT chk_type_paiement CHECK (((type_paiement)::text = ANY ((ARRAY['acompte'::character varying, 'solde'::character varying, 'total'::character varying])::text[]))),
    CONSTRAINT ck_paiements_statut CHECK (((statut)::text = ANY ((ARRAY['en_verification'::character varying, 'confirme'::character varying, 'rejete'::character varying])::text[])))
);


--
-- Name: TABLE paiements; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.paiements IS 'Paiements des rÃ©servations (acompte 60% puis solde)';


--
-- Name: paiements_id_paiement_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.paiements_id_paiement_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: paiements_id_paiement_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.paiements_id_paiement_seq OWNED BY public.paiements.id_paiement;


--
-- Name: points_historique; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.points_historique (
    id_point integer NOT NULL,
    id_client integer NOT NULL,
    id_reservation integer,
    points integer NOT NULL,
    motif character varying(200),
    date_attribution timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: points_historique_id_point_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.points_historique_id_point_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: points_historique_id_point_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.points_historique_id_point_seq OWNED BY public.points_historique.id_point;


--
-- Name: produits_menu; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.produits_menu (
    id_produit integer NOT NULL,
    nom character varying(100) NOT NULL,
    description text,
    prix numeric(10,2) NOT NULL,
    categorie character varying(50) NOT NULL,
    disponible boolean DEFAULT true NOT NULL,
    photo_url character varying(500),
    date_creation timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    stock_actuel integer DEFAULT 0 NOT NULL,
    seuil_alerte integer DEFAULT 5 NOT NULL,
    photo_public_id character varying(255),
    CONSTRAINT chk_prix_produit_positif CHECK ((prix >= (0)::numeric))
);


--
-- Name: TABLE produits_menu; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.produits_menu IS 'Menu du restaurant CafÃ© L''Envol';


--
-- Name: produits_menu_id_produit_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.produits_menu_id_produit_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: produits_menu_id_produit_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.produits_menu_id_produit_seq OWNED BY public.produits_menu.id_produit;


--
-- Name: reservations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reservations (
    id_reservation integer NOT NULL,
    id_client integer,
    id_gestionnaire integer,
    date_debut date NOT NULL,
    date_fin date NOT NULL,
    type_location character varying(20) NOT NULL,
    statut character varying(20) DEFAULT 'en_attente'::character varying NOT NULL,
    montant_total numeric(10,2) NOT NULL,
    date_creation timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    date_validation timestamp without time zone,
    motif_annulation text,
    client_nom character varying(150),
    client_telephone character varying(20),
    creneau character varying(20),
    heure_debut time without time zone NOT NULL,
    heure_fin time without time zone NOT NULL,
    montant_ht numeric(12,2) DEFAULT '0'::numeric NOT NULL,
    montant_tva numeric(12,2) DEFAULT '0'::numeric NOT NULL,
    CONSTRAINT chk_client_present CHECK (((id_client IS NOT NULL) OR (client_nom IS NOT NULL))),
    CONSTRAINT chk_dates_reservation CHECK ((date_fin >= date_debut)),
    CONSTRAINT chk_montant_total_positif CHECK ((montant_total >= (0)::numeric)),
    CONSTRAINT chk_type_location CHECK (((type_location)::text = ANY ((ARRAY['demi_journee'::character varying, 'journee'::character varying, 'mois'::character varying])::text[]))),
    CONSTRAINT ck_reservations_creneau CHECK (((creneau IS NULL) OR ((creneau)::text = ANY ((ARRAY['matin'::character varying, 'apres_midi'::character varying])::text[])))),
    CONSTRAINT ck_reservations_statut CHECK (((statut)::text = ANY ((ARRAY['en_attente'::character varying, 'validee'::character varying, 'confirmee'::character varying, 'annulee'::character varying, 'terminee'::character varying])::text[])))
);


--
-- Name: TABLE reservations; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.reservations IS 'RÃ©servations clients pour les espaces de coworking';


--
-- Name: reservations_espaces; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reservations_espaces (
    id_reservation integer NOT NULL,
    id_espace integer NOT NULL
);


--
-- Name: TABLE reservations_espaces; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.reservations_espaces IS 'Association entre rÃ©servations et espaces (une rÃ©servation peut couvrir plusieurs espaces)';


--
-- Name: reservations_id_reservation_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.reservations_id_reservation_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: reservations_id_reservation_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.reservations_id_reservation_seq OWNED BY public.reservations.id_reservation;


--
-- Name: utilisateurs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.utilisateurs (
    id_utilisateur integer NOT NULL,
    nom character varying(100) NOT NULL,
    prenom character varying(100) NOT NULL,
    email character varying(150) NOT NULL,
    mot_de_passe character varying(255) NOT NULL,
    telephone character varying(20),
    role character varying(20) NOT NULL,
    actif boolean DEFAULT true NOT NULL,
    date_inscription timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    derniere_connexion timestamp without time zone,
    points_fidelite integer DEFAULT 0 NOT NULL,
    CONSTRAINT chk_role CHECK (((role)::text = ANY ((ARRAY['client'::character varying, 'gestionnaire'::character varying, 'vendeur'::character varying, 'admin'::character varying])::text[])))
);


--
-- Name: TABLE utilisateurs; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON TABLE public.utilisateurs IS 'Tous les utilisateurs du systÃ¨me : clients, gestionnaires, vendeurs, admins';


--
-- Name: COLUMN utilisateurs.role; Type: COMMENT; Schema: public; Owner: -
--

COMMENT ON COLUMN public.utilisateurs.role IS 'client | gestionnaire | vendeur | admin';


--
-- Name: utilisateurs_id_utilisateur_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.utilisateurs_id_utilisateur_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: utilisateurs_id_utilisateur_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.utilisateurs_id_utilisateur_seq OWNED BY public.utilisateurs.id_utilisateur;


--
-- Name: commandes id_commande; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.commandes ALTER COLUMN id_commande SET DEFAULT nextval('public.commandes_id_commande_seq'::regclass);


--
-- Name: demandes_evenement id_demande; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.demandes_evenement ALTER COLUMN id_demande SET DEFAULT nextval('public.demandes_evenement_id_demande_seq'::regclass);


--
-- Name: espaces id_espace; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.espaces ALTER COLUMN id_espace SET DEFAULT nextval('public.espaces_id_espace_seq'::regclass);


--
-- Name: evenements id_evenement; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evenements ALTER COLUMN id_evenement SET DEFAULT nextval('public.evenements_id_evenement_seq'::regclass);


--
-- Name: inscriptions_evenement id_inscription; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.inscriptions_evenement ALTER COLUMN id_inscription SET DEFAULT nextval('public.inscriptions_evenement_id_inscription_seq'::regclass);


--
-- Name: logs_admin id_log; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.logs_admin ALTER COLUMN id_log SET DEFAULT nextval('public.logs_admin_id_log_seq'::regclass);


--
-- Name: paiements id_paiement; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paiements ALTER COLUMN id_paiement SET DEFAULT nextval('public.paiements_id_paiement_seq'::regclass);


--
-- Name: points_historique id_point; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.points_historique ALTER COLUMN id_point SET DEFAULT nextval('public.points_historique_id_point_seq'::regclass);


--
-- Name: produits_menu id_produit; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.produits_menu ALTER COLUMN id_produit SET DEFAULT nextval('public.produits_menu_id_produit_seq'::regclass);


--
-- Name: reservations id_reservation; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations ALTER COLUMN id_reservation SET DEFAULT nextval('public.reservations_id_reservation_seq'::regclass);


--
-- Name: utilisateurs id_utilisateur; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.utilisateurs ALTER COLUMN id_utilisateur SET DEFAULT nextval('public.utilisateurs_id_utilisateur_seq'::regclass);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: commande_produits commande_produits_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.commande_produits
    ADD CONSTRAINT commande_produits_pkey PRIMARY KEY (id_commande, id_produit);


--
-- Name: commandes commandes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.commandes
    ADD CONSTRAINT commandes_pkey PRIMARY KEY (id_commande);


--
-- Name: demandes_evenement demandes_evenement_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.demandes_evenement
    ADD CONSTRAINT demandes_evenement_pkey PRIMARY KEY (id_demande);


--
-- Name: espaces espaces_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.espaces
    ADD CONSTRAINT espaces_pkey PRIMARY KEY (id_espace);


--
-- Name: evenements evenements_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evenements
    ADD CONSTRAINT evenements_pkey PRIMARY KEY (id_evenement);


--
-- Name: inscriptions_evenement inscriptions_evenement_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.inscriptions_evenement
    ADD CONSTRAINT inscriptions_evenement_pkey PRIMARY KEY (id_inscription);


--
-- Name: logs_admin logs_admin_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.logs_admin
    ADD CONSTRAINT logs_admin_pkey PRIMARY KEY (id_log);


--
-- Name: paiements paiements_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paiements
    ADD CONSTRAINT paiements_pkey PRIMARY KEY (id_paiement);


--
-- Name: points_historique points_historique_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.points_historique
    ADD CONSTRAINT points_historique_pkey PRIMARY KEY (id_point);


--
-- Name: produits_menu produits_menu_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.produits_menu
    ADD CONSTRAINT produits_menu_pkey PRIMARY KEY (id_produit);


--
-- Name: reservations_espaces reservations_espaces_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations_espaces
    ADD CONSTRAINT reservations_espaces_pkey PRIMARY KEY (id_reservation, id_espace);


--
-- Name: reservations reservations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations
    ADD CONSTRAINT reservations_pkey PRIMARY KEY (id_reservation);


--
-- Name: utilisateurs utilisateurs_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.utilisateurs
    ADD CONSTRAINT utilisateurs_email_key UNIQUE (email);


--
-- Name: utilisateurs utilisateurs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.utilisateurs
    ADD CONSTRAINT utilisateurs_pkey PRIMARY KEY (id_utilisateur);


--
-- Name: idx_cmd_prod_produit; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_cmd_prod_produit ON public.commande_produits USING btree (id_produit);


--
-- Name: idx_commandes_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_commandes_date ON public.commandes USING btree (date_commande);


--
-- Name: idx_commandes_statut; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_commandes_statut ON public.commandes USING btree (statut);


--
-- Name: idx_commandes_vendeur; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_commandes_vendeur ON public.commandes USING btree (id_vendeur);


--
-- Name: idx_espaces_disponible; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_espaces_disponible ON public.espaces USING btree (disponible);


--
-- Name: idx_espaces_type; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_espaces_type ON public.espaces USING btree (type);


--
-- Name: idx_logs_action; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_logs_action ON public.logs_admin USING btree (action);


--
-- Name: idx_logs_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_logs_date ON public.logs_admin USING btree (date_action);


--
-- Name: idx_logs_utilisateur; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_logs_utilisateur ON public.logs_admin USING btree (id_utilisateur);


--
-- Name: idx_paiements_reservation; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_paiements_reservation ON public.paiements USING btree (id_reservation);


--
-- Name: idx_paiements_statut; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_paiements_statut ON public.paiements USING btree (statut);


--
-- Name: idx_points_client; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_points_client ON public.points_historique USING btree (id_client);


--
-- Name: idx_produits_categorie; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_produits_categorie ON public.produits_menu USING btree (categorie);


--
-- Name: idx_produits_disponible; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_produits_disponible ON public.produits_menu USING btree (disponible);


--
-- Name: idx_res_esp_espace; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_res_esp_espace ON public.reservations_espaces USING btree (id_espace);


--
-- Name: idx_reservations_client; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_reservations_client ON public.reservations USING btree (id_client);


--
-- Name: idx_reservations_dates; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_reservations_dates ON public.reservations USING btree (date_debut, date_fin);


--
-- Name: idx_reservations_statut; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_reservations_statut ON public.reservations USING btree (statut);


--
-- Name: idx_utilisateurs_email; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_utilisateurs_email ON public.utilisateurs USING btree (email);


--
-- Name: idx_utilisateurs_role; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_utilisateurs_role ON public.utilisateurs USING btree (role);


--
-- Name: ix_demandes_evenement_id_client; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_demandes_evenement_id_client ON public.demandes_evenement USING btree (id_client);


--
-- Name: ix_demandes_evenement_statut; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_demandes_evenement_statut ON public.demandes_evenement USING btree (statut);


--
-- Name: ix_evenements_date_debut; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_evenements_date_debut ON public.evenements USING btree (date_debut);


--
-- Name: ix_inscriptions_evenement_id_evenement; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_inscriptions_evenement_id_evenement ON public.inscriptions_evenement USING btree (id_evenement);


--
-- Name: uq_paiements_reference_mode; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_paiements_reference_mode ON public.paiements USING btree (mode_paiement, reference) WHERE ((reference IS NOT NULL) AND ((statut)::text <> 'rejete'::text));


--
-- Name: commande_produits trg_recalc_commande_delete; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_recalc_commande_delete AFTER DELETE ON public.commande_produits FOR EACH ROW EXECUTE FUNCTION public.recalculer_montant_commande();


--
-- Name: commande_produits trg_recalc_commande_insert; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_recalc_commande_insert AFTER INSERT ON public.commande_produits FOR EACH ROW EXECUTE FUNCTION public.recalculer_montant_commande();


--
-- Name: commande_produits trg_recalc_commande_update; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_recalc_commande_update AFTER UPDATE ON public.commande_produits FOR EACH ROW EXECUTE FUNCTION public.recalculer_montant_commande();


--
-- Name: commande_produits commande_produits_id_commande_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.commande_produits
    ADD CONSTRAINT commande_produits_id_commande_fkey FOREIGN KEY (id_commande) REFERENCES public.commandes(id_commande) ON DELETE CASCADE;


--
-- Name: commande_produits commande_produits_id_produit_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.commande_produits
    ADD CONSTRAINT commande_produits_id_produit_fkey FOREIGN KEY (id_produit) REFERENCES public.produits_menu(id_produit) ON DELETE RESTRICT;


--
-- Name: commandes commandes_id_client_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.commandes
    ADD CONSTRAINT commandes_id_client_fkey FOREIGN KEY (id_client) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE SET NULL;


--
-- Name: commandes commandes_id_vendeur_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.commandes
    ADD CONSTRAINT commandes_id_vendeur_fkey FOREIGN KEY (id_vendeur) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE RESTRICT;


--
-- Name: demandes_evenement demandes_evenement_id_client_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.demandes_evenement
    ADD CONSTRAINT demandes_evenement_id_client_fkey FOREIGN KEY (id_client) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE CASCADE;


--
-- Name: demandes_evenement demandes_evenement_id_espace_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.demandes_evenement
    ADD CONSTRAINT demandes_evenement_id_espace_fkey FOREIGN KEY (id_espace) REFERENCES public.espaces(id_espace) ON DELETE SET NULL;


--
-- Name: demandes_evenement demandes_evenement_id_traiteur_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.demandes_evenement
    ADD CONSTRAINT demandes_evenement_id_traiteur_fkey FOREIGN KEY (id_traiteur) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE SET NULL;


--
-- Name: evenements evenements_id_createur_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evenements
    ADD CONSTRAINT evenements_id_createur_fkey FOREIGN KEY (id_createur) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE SET NULL;


--
-- Name: evenements evenements_id_espace_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evenements
    ADD CONSTRAINT evenements_id_espace_fkey FOREIGN KEY (id_espace) REFERENCES public.espaces(id_espace) ON DELETE SET NULL;


--
-- Name: inscriptions_evenement inscriptions_evenement_id_evenement_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.inscriptions_evenement
    ADD CONSTRAINT inscriptions_evenement_id_evenement_fkey FOREIGN KEY (id_evenement) REFERENCES public.evenements(id_evenement) ON DELETE CASCADE;


--
-- Name: logs_admin logs_admin_id_utilisateur_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.logs_admin
    ADD CONSTRAINT logs_admin_id_utilisateur_fkey FOREIGN KEY (id_utilisateur) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE SET NULL;


--
-- Name: paiements paiements_id_reservation_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paiements
    ADD CONSTRAINT paiements_id_reservation_fkey FOREIGN KEY (id_reservation) REFERENCES public.reservations(id_reservation) ON DELETE CASCADE;


--
-- Name: paiements paiements_id_verificateur_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paiements
    ADD CONSTRAINT paiements_id_verificateur_fkey FOREIGN KEY (id_verificateur) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE SET NULL;


--
-- Name: points_historique points_historique_id_client_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.points_historique
    ADD CONSTRAINT points_historique_id_client_fkey FOREIGN KEY (id_client) REFERENCES public.utilisateurs(id_utilisateur);


--
-- Name: points_historique points_historique_id_reservation_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.points_historique
    ADD CONSTRAINT points_historique_id_reservation_fkey FOREIGN KEY (id_reservation) REFERENCES public.reservations(id_reservation);


--
-- Name: reservations_espaces reservations_espaces_id_espace_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations_espaces
    ADD CONSTRAINT reservations_espaces_id_espace_fkey FOREIGN KEY (id_espace) REFERENCES public.espaces(id_espace) ON DELETE RESTRICT;


--
-- Name: reservations_espaces reservations_espaces_id_reservation_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations_espaces
    ADD CONSTRAINT reservations_espaces_id_reservation_fkey FOREIGN KEY (id_reservation) REFERENCES public.reservations(id_reservation) ON DELETE CASCADE;


--
-- Name: reservations reservations_id_client_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations
    ADD CONSTRAINT reservations_id_client_fkey FOREIGN KEY (id_client) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE RESTRICT;


--
-- Name: reservations reservations_id_gestionnaire_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations
    ADD CONSTRAINT reservations_id_gestionnaire_fkey FOREIGN KEY (id_gestionnaire) REFERENCES public.utilisateurs(id_utilisateur) ON DELETE SET NULL;


--
-- PostgreSQL database dump complete
--

\unrestrict fdAuJWZcrJ1dvOOd5AvEpl4FbFVjtz0rDjRUL8SZH12mffPvKSkSuP01NacraV2

