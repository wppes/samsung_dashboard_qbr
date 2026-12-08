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
