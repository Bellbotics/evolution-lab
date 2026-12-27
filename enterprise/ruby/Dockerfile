FROM ruby:3.3
COPY Gemfile /gems/Gemfile
ENV BUNDLE_GEMFILE=/gems/Gemfile
RUN bundle install --jobs 4
WORKDIR /tmp
