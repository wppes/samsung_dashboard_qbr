create table public.dashboard_data (
    dataset text not null,
    row_number integer not null check (row_number >= -1),
    container_type text not null check (container_type in ('array', 'value', 'object')),
    row_data jsonb not null,
    primary key (dataset, row_number)
);

create table public.dashboard_access (
    user_id uuid primary key references auth.users (id) on delete cascade
);

alter table public.dashboard_data enable row level security;
alter table public.dashboard_access enable row level security;

create policy "Users can read their own dashboard access"
    on public.dashboard_access
    for select
    to authenticated
    using ((select auth.uid()) = user_id);

create policy "Authenticated users can read dashboard data"
    on public.dashboard_data
    for select
    to authenticated
    using (
        exists (
            select 1
            from public.dashboard_access
            where user_id = (select auth.uid())
        )
    );

grant select on public.dashboard_data to authenticated;
grant select on public.dashboard_access to authenticated;
grant all on public.dashboard_data to service_role;
grant all on public.dashboard_access to service_role;

create or replace function public.replace_dashboard_data(p_rows jsonb)
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
    imported_count integer;
begin
    if jsonb_typeof(p_rows) is distinct from 'array' then
        raise exception 'p_rows must be a JSON array';
    end if;

    delete from public.dashboard_data where true;

    insert into public.dashboard_data (dataset, row_number, container_type, row_data)
    select dataset, row_number, container_type, row_data
    from jsonb_to_recordset(p_rows) as row_data(
        dataset text,
        row_number integer,
        container_type text,
        row_data jsonb
    );

    get diagnostics imported_count = row_count;
    return imported_count;
end;
$$;

revoke all on function public.replace_dashboard_data(jsonb) from public, anon, authenticated;
grant execute on function public.replace_dashboard_data(jsonb) to service_role;
