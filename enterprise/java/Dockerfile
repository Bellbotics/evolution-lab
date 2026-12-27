FROM maven:3.9-eclipse-temurin-21 AS build
COPY pom.xml .
RUN mvn -B -q dependency:copy-dependencies -DoutputDirectory=/libs
FROM eclipse-temurin:21-jdk-jammy
COPY --from=build /libs /libs
WORKDIR /tmp
