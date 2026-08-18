# {{ project_name }}

{{ description }}

## Stack

- Node.js + Express
- MVC layout: controllers, services, routes, middlewares, models, config

## Getting started

```bash
npm install
npm run dev
```

## Scripts

| Command        | Description              |
| -------------- | ------------------------ |
| `npm run dev`  | Start with auto-reload   |
| `npm start`    | Start the server         |
| `npm test`     | Run tests (node:test)    |

## Layout

```
src/
├── controllers/   HTTP handling
├── services/      business logic
├── routes/        route definitions
├── middlewares/   request middlewares
├── models/        data models
├── config/        configuration
└── app.js         express application
```