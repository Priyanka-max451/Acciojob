ALTER TABLE dishes ADD CHECK(diet IN ('veg','egg','nonveg')),
 ADD CHECK(NOT jain OR diet='veg'), ADD CHECK(spice IN ('0','1','2','3','4','5'));
ALTER TABLE restaurants ALTER COLUMN lat SET NOT NULL, ALTER COLUMN lon SET NOT NULL;
ALTER TABLE order_events ADD CHECK(state IN ('PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED','CANCELLED'));
CREATE INDEX event_time ON order_events(oid,at);
CREATE INDEX session_expiry ON sessions(expires);
CREATE INDEX conversation_owner ON conversations(uid);
CREATE INDEX message_thread ON messages(conversation,id);
CREATE INDEX execution_time ON executions(uid,created_at);
CREATE FUNCTION protect_snapshot() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Immutable order snapshot';
END
$$;
CREATE TRIGGER freeze_items BEFORE UPDATE OR DELETE ON order_items
FOR EACH ROW EXECUTE FUNCTION protect_snapshot();
CREATE TRIGGER freeze_orders BEFORE UPDATE OR DELETE ON orders
FOR EACH ROW EXECUTE FUNCTION protect_snapshot();
