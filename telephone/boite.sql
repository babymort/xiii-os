-- La boîte aux lettres du relais : une demande laissée au PC éteint, et sa réponse. Projet Supabase « gustave ».
-- Tout y est chiffré par le téléphone ou le PC avant d'arriver. Personne ne lit la table : seulement deux fonctions, qui demandent le nom secret de la case.
create table if not exists public.gustave_courrier (id bigint generated always as identity primary key, canal text not null, corps text not null, le timestamptz not null default now());
create index if not exists gustave_courrier_canal on public.gustave_courrier (canal, id);
alter table public.gustave_courrier enable row level security;
revoke all on public.gustave_courrier from anon, authenticated;

create or replace function public.gustave_poser(canal text, corps text) returns boolean language plpgsql security definer set search_path = '' as $$
begin
  if gustave_poser.canal !~ '^[A-Za-z0-9_-]{22}$' or length(gustave_poser.corps) not between 20 and 90000 then return false; end if;
  delete from public.gustave_courrier c where c.le < now() - interval '7 days';
  if (select count(*) from public.gustave_courrier c where c.canal = gustave_poser.canal) >= 20 or pg_total_relation_size('public.gustave_courrier') > 200000000 then return false; end if;
  insert into public.gustave_courrier (canal, corps) values (gustave_poser.canal, gustave_poser.corps); return true;
end $$;

create or replace function public.gustave_prendre(canal text) returns setof text language sql security definer set search_path = '' as $$
  with pris as (delete from public.gustave_courrier c where c.canal = gustave_prendre.canal returning c.id, c.corps) select corps from pris order by id
$$;

revoke all on function public.gustave_poser(text, text), public.gustave_prendre(text) from public, authenticated;
grant execute on function public.gustave_poser(text, text), public.gustave_prendre(text) to anon;
