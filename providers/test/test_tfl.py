# -*- coding: utf-8 -*-

# Copyright (C) 2016 Osmo Salomaa
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

import pan.test
import urllib.parse


class TestModule(pan.test.TestCase):

    def setup_method(self, method):
        self.provider = pan.Provider("tfl")

    def test_find_departures(self):
        stops = ["940GZZLUESQ", "HUBEUS"]
        departures = self.provider.find_departures(stops)
        departures = list(map(pan.AttrDict, departures))
        for departure in departures:
            assert departure.destination
            assert departure.line
            assert departure.stop
            assert departure.time

    def test_find_lines(self):
        stops = ["940GZZLUESQ", "HUBEUS"]
        lines = self.provider.find_lines(stops)
        lines = list(map(pan.AttrDict, lines))
        assert lines
        for line in lines:
            assert line.color
            assert line.destination
            assert line.id
            assert line.name

    def test_find_nearby_stops(self):
        stops = self.provider.find_nearby_stops(-0.139, 51.535)
        stops = list(map(pan.AttrDict, stops))
        assert stops
        for stop in stops:
            assert stop.color
            assert stop.description
            assert stop.id
            assert stop.name
            assert stop.x
            assert stop.y

    def test_find_stops(self):
        stops = self.provider.find_stops("mornington", -0.139, 51.535)
        stops = list(map(pan.AttrDict, stops))
        assert stops
        for stop in stops:
            assert stop.color
            assert stop.description
            assert stop.id
            assert stop.name
            assert stop.x
            assert stop.y

    def test_find_stops_expands_pairs(self, monkeypatch):
        pair = "490G00007341"
        east = "490007341E"
        west = "490007341W"
        tube = "940GZZLUMTC"

        def match(id, name, modes):
            return dict(id=id, name=name, modes=modes, lat=51.52, lon=-0.04)

        def child(id, letter, lon):
            return dict(id=id, commonName="Regents Canal", stopLetter=letter,
                        stopType="NaptanPublicBusCoachTram", modes=["bus"],
                        lat=51.52, lon=lon)

        def get_json(url):
            path = urllib.parse.urlsplit(url).path
            if path.startswith("/StopPoint/Search"):
                return dict(matches=[match(pair, "Regents Canal", ["bus"]),
                                     match(east, "Regents Canal", ["bus"]),
                                     match(tube, "Mornington Crescent", ["tube"])])
            if path == "/StopPoint/{}/Arrivals".format(west):
                return [dict(destinationName="Mile End", lineName="205",
                             expectedArrival="2026-11-28T12:00:00Z")]
            assert set(path.split("/")[-1].split(",")) == {pair, east}
            # TfL can return just the parent even when a child ID was requested.
            return dict(id=pair, stopType="NaptanOnstreetBusCoachStopPair",
                        children=[child(east, "E", -0.03709),
                                  child(west, "F", -0.03669)])

        monkeypatch.setattr(pan.http, "get_json", get_json)
        stops = self.provider.find_stops("regents canal", -0.04, 51.52)
        assert [(stop["id"], stop["name"], stop["x"]) for stop in stops] == [
            (east, "Regents Canal (E)", -0.03709),
            (west, "Regents Canal (F)", -0.03669),
            (tube, "Mornington Crescent", -0.04),
        ]
        departures = self.provider.find_departures([stops[1]["id"]])
        assert [(item["stop"], item["line"]) for item in departures] == [(west, "205")]

    def test_find_stops_expands_single_child_pair(self, monkeypatch):
        query = "King's Cross Road / Pentonville Road"
        pair = "490G000700"
        child = "490010929L"

        def get_json(url):
            url = urllib.parse.urlsplit(url)
            if url.path == "/StopPoint/Search":
                assert urllib.parse.parse_qs(url.query)["query"] == [query]
                return dict(matches=[dict(id=pair, name=query, modes=["bus"],
                                          lat=51.53, lon=-0.12)])
            assert url.path == "/StopPoint/" + pair
            return [dict(id=pair, stopType="NaptanOnstreetBusCoachStopPair",
                         children=[dict(id=child, commonName=query, stopLetter="L",
                                        stopType="NaptanPublicBusCoachTram",
                                        modes=["bus"], lat=51.53055, lon=-0.11791)])]

        monkeypatch.setattr(pan.http, "get_json", get_json)
        stops = self.provider.find_stops(query, -0.12, 51.53)
        assert [(stop["id"], stop["name"]) for stop in stops] == [
            (child, query + " (L)"),
        ]

    def test_find_stops_expands_royal_london_hospital_cluster(self, monkeypatch):
        name = "Royal London Hospital"
        cluster = "490G000793"
        children = [
            dict(id=id, commonName=name, stopLetter=letter, modes=["bus"],
                 stopType="NaptanPublicBusCoachTram", lat=51.52, lon=-0.06)
            for id, letter in [("490009278H", "H"), ("490009278L", "L")]
        ]

        def get_json(url):
            path = urllib.parse.urlsplit(url).path
            if path == "/StopPoint/Search":
                return dict(matches=[dict(id=cluster, name=name, modes=["bus"],
                                          lat=51.52, lon=-0.06)])
            assert path == "/StopPoint/" + cluster
            return dict(id=cluster, stopType="NaptanOnstreetBusCoachStopCluster",
                        children=children)

        monkeypatch.setattr(pan.http, "get_json", get_json)
        stops = self.provider.find_stops(name, -0.06, 51.52)
        assert [(stop["id"], stop["name"]) for stop in stops] == [
            ("490009278H", name + " (H)"),
            ("490009278L", name + " (L)"),
        ]

    def test_find_stops_keeps_boarding_points_and_multimode_stations(self, monkeypatch):
        def match(id, modes):
            return dict(id=id, name=id, modes=modes, lat=51.52, lon=-0.06)

        bus = dict(id="boarding-point", stopType="NaptanPublicBusCoachTram",
                   stopLetter="A", modes=["bus"])
        bay = dict(id="bay", commonName="Coach bay", stopType="NaptanCoachBay")
        waypoint = dict(id="waypoint", stopType="NaptanBusWayPoint")
        pair = dict(id="pair", stopType="NaptanOnstreetBusCoachStopPair",
                    children=[waypoint, bus, bay])
        group = dict(id="group", stopType="NaptanBusCoachStation", children=[pair])
        station = dict(id="station", stopType="NaptanMetroStation", children=[pair])

        def get_json(url):
            path = urllib.parse.urlsplit(url).path
            if path == "/StopPoint/Search":
                return dict(matches=[match("boarding-point", ["bus"]),
                                     match("group", ["bus"]),
                                     match("waypoint", ["bus"]),
                                     match("station", ["bus", "tube"])])
            return [group, station]

        monkeypatch.setattr(pan.http, "get_json", get_json)
        stops = self.provider.find_stops("central", -0.06, 51.52)
        assert [(stop["id"], stop["name"]) for stop in stops] == [
            ("boarding-point", "boarding-point (A)"),
            ("bay", "Coach bay"),
            ("station", "station"),
        ]
