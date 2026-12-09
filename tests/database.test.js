const { Client } = require('pg');

// Local route tests need no database. CI explicitly enables this integration test.
const databaseTest = process.env.TEST_DATABASE === 'true' ? test : test.skip;

databaseTest('PostgreSQL accepts a real query', async () => {
  const client = new Client({ connectionTimeoutMillis: 5000 });
  try {
    await client.connect();
    const result = await client.query('SELECT 1 AS value');
    expect(result.rows).toEqual([{ value: 1 }]);
  } finally {
    await client.end();
  }
}, 15000);
