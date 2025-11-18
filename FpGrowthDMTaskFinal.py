import pandas
from itertools import combinations
import tkinter as tk

class Node:
    def __init__(self, item, parent):
        self.item=item
        self.support=1
        self.children={}
        self.next=None
        self.parent=parent

    def increase(self):
        self.support+=1


class FpTree:
    def __init__(self):
        self.root=Node("root", None)
        self.groupedItems={}

    def update_grouped_items(self, node):
        if node.item in self.groupedItems:
            current=self.groupedItems[node.item]
            while current.next is not None:
                current=current.next
            current.next=node
        else:
            self.groupedItems[node.item]=node

    def build_path(self, transaction):

        current_node=self.root

        for item in transaction:
            if item in current_node.children:
                current_node.children[item].increase()
                current_node=current_node.children[item]
            else:
                new_node=Node(item, current_node)
                current_node.children[item]=new_node
                self.update_grouped_items(new_node)
                current_node=new_node

class FpTreeVisualizer:
    def __init__(self, root_node):
        self.root_node = root_node
        self.root = tk.Tk()
        self.root.title("FP Tree")
        self.canvas_width = 800
        self.canvas_height = 600
        self.canvas = tk.Canvas(self.root, width=self.canvas_width, height=self.canvas_height, bg="white")
        self.canvas.pack(fill="both", expand=True)
        self.node_radius = 20
        self.h_spacing = 150
        self.v_spacing = 60
        self.x_start = self.canvas_width // 2
        self.y_start = 30

    def draw_node(self, node, x, y, current_h_spacing):
        self.canvas.create_oval(x - self.node_radius, y - self.node_radius,
                                x + self.node_radius, y + self.node_radius,
                                fill = "#ADD8E6", outline = "#333")

        label = f"{node.item}:{node.support}"
        if node.item == "root":
            label = "ROOT"

        self.canvas.create_text(x, y, text=label, font = ('Arial', 8, 'bold'))

        children = list(node.children.values())
        number_of_children = len(children)

        if number_of_children == 0:
            return

        next_y = y + self.v_spacing

        child_span_width = current_h_spacing * (number_of_children - 1)

        next_x = x - child_span_width / 2

        next_h_spacing = current_h_spacing * 0.5
        if next_h_spacing < 50:
            next_h_spacing = 50

        for index, child in enumerate(children):
            child_x = next_x + index * current_h_spacing

            self.canvas.create_line(x, y + self.node_radius, child_x, next_y - self.node_radius, fill = "gray", arrow = tk.LAST)
            self.draw_node(child, child_x, next_y, next_h_spacing)


    def draw_tree(self):
        self.canvas.delete("all")

        self.draw_node(self.root_node, self.x_start, self.y_start, self.h_spacing)
        self.root.mainloop()

class FpGrowth:
    def __init__(self, sup, conf):
        self.minSup=sup
        self.minConf=conf
        self.fpTree=FpTree()
        self.transactions=[]
        self.uniqueItems={}
        self.frequentItems={}
        self.frequentItemSets={}
        self.associationRules=[]

    def load_data(self, path):
        table=pandas.read_csv(path)
        self.transactions=[]
        for transaction in table["items"]:
            items=transaction.split(",")
            self.transactions.append(items)

        print(self.transactions)

    def get_unique_items(self):
        self.uniqueItems={}
        for transaction in self.transactions:
            old=[]
            for item in transaction:
                if item in old:
                    continue
                old.append(item)
                if item not in self.uniqueItems:
                    self.uniqueItems.update({item: 1})
                else:
                    self.uniqueItems[item]+=1

        print("Unique items:")
        print(self.uniqueItems)

    def get_frequent_items(self):
        self.frequentItems={}
        for item in self.uniqueItems:
            if self.uniqueItems[item]>=self.minSup:
                self.frequentItems.update({item: self.uniqueItems[item]})
        self.frequentItems=dict(sorted(self.frequentItems.items(), key=lambda x: (x[1]), reverse=True))
        print("Frequent items:")
        print(self.frequentItems)

    def remove_unfrequent_items(self):
        newTransactions=[]
        for transaction in self.transactions:
            new_transaction=[]
            old = []
            for item in transaction:
                if item in self.frequentItems and item not in old:
                    new_transaction.append(item)
                old.append(item)
            if len(new_transaction)>0:
                newTransactions.append(new_transaction)
        self.transactions=newTransactions
        print("Unfrequent items removed:")
        print(self.transactions)

    def sort_transactions(self):
        newTransactions=[]

        for transaction in self.transactions:
            newTrans = sorted(transaction, key= lambda x: self.frequentItems[x], reverse=True)
            newTransactions.append(newTrans)

        self.transactions=newTransactions
        print("Sorted transactions:")
        print(self.transactions)


    def build_fp_tree(self):
        self.fpTree = FpTree()
        for transaction in self.transactions:
            self.fpTree.build_path(transaction)


    def find_prefix_paths(self, node):
        paths = []
        currNodeInHeader = node
        while currNodeInHeader is not None:
            path = []
            temp_node = currNodeInHeader.parent
            while temp_node is not None and temp_node.item != "root":
                path.insert(0, temp_node.item)
                temp_node = temp_node.parent
            if path:
                paths.append((path, currNodeInHeader.support))
            currNodeInHeader = currNodeInHeader.next

        return paths


    def build_conditional_fptree(self, condPatternInit, min_sup):
        conditionalFpTree = FpTree()
        condUniqueItems = {}
        for path, support in condPatternInit:
            for item in path:
                condUniqueItems[item] = condUniqueItems.get(item, 0) + support

        condFrequentItems = {}
        for item, count in condUniqueItems.items():
            if count >= min_sup:
                condFrequentItems[item] = count

        condSortedItemsKeys = sorted(condFrequentItems.keys(),
                                     key=lambda x: (condFrequentItems[x], x),
                                     reverse=True)
        item_order_map = {item: i for i, item in enumerate(condSortedItemsKeys)}

        for path, support in condPatternInit:
            filteredSortedPath = sorted([item for item in path if item in condFrequentItems],
                                        key=lambda x: item_order_map.get(x, float('inf')))

            currNode = conditionalFpTree.root
            for item in filteredSortedPath:
                if item in currNode.children:
                    currNode.children[item].support += support
                    currNode = currNode.children[item]
                else:
                    new_node = Node(item, currNode)
                    new_node.support = support
                    currNode.children[item] = new_node
                    conditionalFpTree.update_grouped_items(new_node)
                    currNode = new_node
        return conditionalFpTree, condFrequentItems

    def mining_conditional_patterns(self, targetFpTree, current_prefix):
        currentTreeItemSupport = {}
        for item, head_node in targetFpTree.groupedItems.items():  # delete
            tempNode = head_node
            totalSup = 0
            while tempNode is not None:
                totalSup += tempNode.support
                tempNode = tempNode.next
            currentTreeItemSupport[item] = totalSup

        itemsSortedBySup = sorted(currentTreeItemSupport.keys(), key=lambda item: (currentTreeItemSupport[item]))

        for item in itemsSortedBySup:
            new_pattern = [item] + current_prefix
            self.frequentItemSets[tuple(new_pattern)] = currentTreeItemSupport[item]
            patternBaseConditional = self.find_prefix_paths(targetFpTree.groupedItems[item])

            if patternBaseConditional:
                condiTree, condiFrequentItemsMap = self.build_conditional_fptree(patternBaseConditional, self.minSup)
                if condiTree.root.children:
                    self.mining_conditional_patterns(condiTree, new_pattern)

    def mining_frequent_itemsets(self):
        self.frequentItemSets = {}
        self.mining_conditional_patterns(self.fpTree, [])

        print("Frequent Itemsets:")
        sortedSets = sorted(self.frequentItemSets.items(), key=lambda x: (x[1]), reverse=True)

        for itemset, support in sortedSets:
            print(f"{list(itemset)}: {support}")

        return self.frequentItemSets

    def generate_association_rules(self):
        self.associationRules = []

        #Hello
        transCount = len(self.transactions)
        for itemSetTuple, itemset_support_count in self.frequentItemSets.items():
            itemset = list(itemSetTuple)

            if len(itemset) > 1:
                for i in range(1, len(itemset)):
                    for antecedent in combinations(itemset, i):
                        antecedent_tuple = tuple(antecedent)
                        consequent_tuple = tuple(set(itemset) - set(antecedent))

                        if antecedent_tuple in self.frequentItemSets:
                            antecedent_support_count = self.frequentItemSets[antecedent_tuple]
                            consequent_support_count = self.frequentItemSets.get(consequent_tuple, 0)

                            support_ab = itemset_support_count / transCount

                            confidence = itemset_support_count / antecedent_support_count

                            support_b = consequent_support_count / transCount

                            lift = 0.0
                            if support_b > 0:
                                lift = confidence / support_b


                            self.associationRules.append({
                                "antecedent": list(antecedent),
                                "consequent": list(consequent_tuple),
                                "support": support_ab, 
                                "confidence": confidence,
                                "lift": lift
                            })
        print("\nGenerated Association Rules:")
        sorted_rules = sorted(self.associationRules, key=lambda x: len(x['antecedent']), reverse=True)
        for rule in sorted_rules:
            print(f"{rule['antecedent']} -> {rule['consequent']} (Support: {rule['support']:.2f}, Confidence: {rule['confidence']:.2f} , Lift: {rule['lift']:.2f})", end=" ")
            if rule['confidence']  >= self.minConf and rule['support'] * 100 >= self.minSup:
                print("[Strong rule]")
            else:
                print("")

        return self.associationRules

    def present_fp_tree(self):
        if not self.fpTree or not self.fpTree.root.children:
            print("FP Tree is empty or not built yet")
            return

        visualizer = FpTreeVisualizer(self.fpTree.root)
        visualizer.draw_tree()

algo=FpGrowth(3, 0.8)
algo.load_data("data.csv")

algo.get_unique_items()
print("\n")

algo.get_frequent_items()
print("\n")

algo.remove_unfrequent_items()
print("\n")

algo.sort_transactions()
print("\n")

algo.build_fp_tree()
algo.mining_frequent_itemsets()
print("\n")
algo.generate_association_rules()

print("\n")

algo.present_fp_tree()