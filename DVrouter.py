####################################################
# DVrouter.py
# Name:
# HUID:
#####################################################

import json

from packet import Packet
from router import Router

INF = 16
class DVrouter(Router):
    """Distance vector routing protocol implementation.

    Add your own class fields and initialization code (e.g. to create forwarding table
    data structures). See the `Router` base class for docstrings of the methods to
    override.
    """

    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)  # Initialize base class - DO NOT REMOVE
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        # TODO
        #   add your own class fields and initialization code here 
        self.port_to_nbr = {}  
        self.nbr_port = {}  
        self.nbr_cost = {}  
        self.heard = {}  
        self.routes = {} 

    def handle_packet(self, port, packet):
        """Process incoming packet."""
        # TODO
        if packet.is_traceroute:
            # Hint: this is a normal data packet
            # If the forwarding table contains packet.dst_addr
            #   send packet based on forwarding table, e.g., self.send(port, packet)
            entry = self.routes.get(packet.dst_addr)
            if entry is not None:
                self.send(self.nbr_port[entry[1]], packet)
            return
    
        nbr = self.port_to_nbr.get(port)
        if nbr is None:
            return
        vector = {dest: cost for dest, cost in json.loads(packet.content)}
        if self.heard.get(nbr) == vector:
            return  
        self.heard[nbr] = vector
        if self.rebuild_routes():
            self.advertise()

    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""
        # TODO
        #   update the distance vector of this router
        #   update the forwarding table
        #   broadcast the distance vector of this router to neighbors
        self.port_to_nbr[port] = endpoint
        self.nbr_port[endpoint] = port
        self.nbr_cost[endpoint] = cost
        self.rebuild_routes()
        self.advertise()

    def handle_remove_link(self, port):
        """Handle removed link."""
        # TODO
        #   update the distance vector of this router
        #   update the forwarding table
        #   broadcast the distance vector of this router to neighbors
        nbr = self.port_to_nbr.pop(port, None)
        if nbr is None:
            return
        self.nbr_port.pop(nbr, None)
        self.nbr_cost.pop(nbr, None)
        self.heard.pop(nbr, None)  
        if self.rebuild_routes():
            self.advertise()

    def handle_time(self, time_ms):
        """Handle current time."""
        if time_ms - self.last_time >= self.heartbeat_time:
            self.last_time = time_ms
            # TODO
            #   broadcast the distance vector of this router to neighbors
            self.advertise() 

    def rebuild_routes(self):
        destinations = set(self.nbr_cost)
        for vector in self.heard.values():
            destinations.update(vector)
        destinations.discard(self.addr)

        new_routes = {}
        for dest in destinations:
            best = None
            for nbr in sorted(self.nbr_cost):
                if dest == nbr:
                    total = self.nbr_cost[nbr]
                else:
                    total = self.nbr_cost[nbr] + self.heard.get(nbr, {}).get(dest, INF)
                if total < INF and (best is None or total < best[0]):
                    best = (total, nbr)
            if best is not None:
                new_routes[dest] = best

        changed = new_routes != self.routes
        self.routes = new_routes
        return changed

    def advertise(self):
        for nbr, port in self.nbr_port.items():
            pairs = [[self.addr, 0]]
            for dest, (cost, via) in self.routes.items():
                pairs.append([dest, INF if via == nbr and dest != nbr else cost])
            self.send(port, Packet(Packet.ROUTING, self.addr, nbr, json.dumps(pairs)))

    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        # TODO
        #   NOTE This method is for your own convenience and will not be graded
        rows = [f"{d}->{via}({c})" for d, (c, via) in sorted(self.routes.items())]
        return f"DVrouter(addr={self.addr}, routes=[{' '.join(rows)}])"
