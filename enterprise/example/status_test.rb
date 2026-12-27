require_relative 'status'
raise 'Unexpected response' unless Status.call({'PATH_INFO'=>'/status/west'}).first == 200
