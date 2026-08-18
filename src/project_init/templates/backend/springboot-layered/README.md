# {{ project_name }}

{{ description }}

## Stack

- Java 17 / Spring Boot 3 / Maven
- Layered architecture: controller, service, repository, model, config

## Getting started

```bash
mvn spring-boot:run
```

## Tests

```bash
mvn test
```

## Layout

```
src/main/java/
├── controller/   HTTP endpoints
├── service/      business logic
├── repository/   data access
├── model/        entities
└── config/       configuration
```